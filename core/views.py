from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.contrib import messages
from django.core.mail import send_mail
from datetime import date

from .forms import CustomUserCreationForm, BudgetForm
from .utils import create_default_categories
from .models import Transaction, Budget, Category

from rest_framework import viewsets, permissions
from .serializers import TransactionSerializer, BudgetSerializer, CategorySerializer

# -------------------------------
# DRF API ViewSets
# -------------------------------

class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class BudgetViewSet(viewsets.ModelViewSet):
    serializer_class = BudgetSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Category.objects.filter(user=self.request.user)

# -------------------------------
# HTML Views
# -------------------------------

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid credentials.")
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            create_default_categories(user)
            login(request, user)
            messages.success(request, "Account created and logged in successfully!")
            return redirect('dashboard')
    else:
        form = CustomUserCreationForm()
    return render(request, 'register.html', {'form': form})

@login_required
def dashboard_view(request):
    incomes = Transaction.objects.filter(user=request.user, category__type='income')
    expenses = Transaction.objects.filter(user=request.user, category__type='expense')
    categories = Category.objects.filter(user=request.user)

    if not categories.exists():
        create_default_categories(request.user)
        categories = Category.objects.filter(user=request.user)

    total_income = incomes.aggregate(Sum('amount'))['amount__sum'] or 0
    total_expense = expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    total_savings = total_income - total_expense

    return render(request, 'dashboard.html', {
        'incomes': incomes,
        'expenses': expenses,
        'categories': categories,
        'today': date.today(),
        'total_income': total_income,
        'total_expense': total_expense,
        'total_savings': total_savings,
    })

@login_required
def add_transaction(request):
    if request.method == 'POST':
        try:
            category_id = int(request.POST.get('category'))
            amount = request.POST.get('amount')
            date_ = request.POST.get('date')
            description = request.POST.get('description')
            receipt = request.FILES.get('receipt')  # ✅

            category = Category.objects.get(id=category_id, user=request.user)
            Transaction.objects.create(
                user=request.user,
                category=category,
                amount=amount,
                date=date_,
                description=description,
                receipt=receipt  # ✅
            )
            messages.success(request, "Transaction added successfully!")
        except (Category.DoesNotExist, ValueError, TypeError):
            messages.error(request, "Invalid category or form data.")
    return redirect('dashboard')

@login_required
def edit_transaction(request, txn_id):
    txn = get_object_or_404(Transaction, id=txn_id, user=request.user)
    if request.method == 'POST':
        txn.category_id = request.POST.get('category')
        txn.amount = request.POST.get('amount')
        txn.date = request.POST.get('date')
        txn.description = request.POST.get('description')

        # ✅ Update receipt if a new one is uploaded
        if 'receipt' in request.FILES:
            txn.receipt = request.FILES['receipt']

        txn.save()
        messages.success(request, "Transaction updated successfully!")
        return redirect('dashboard')

    categories = Category.objects.filter(user=request.user)
    return render(request, 'edit_transaction.html', {
        'txn': txn,
        'categories': categories,
    })

@login_required
def delete_transaction(request, txn_id):
    txn = get_object_or_404(Transaction, id=txn_id, user=request.user)
    txn.delete()
    messages.success(request, "Transaction deleted.")
    return redirect('dashboard')

def landing_view(request):
    return render(request, 'landing.html')

@login_required
def report_view(request):
    today = date.today()
    year = int(request.GET.get('year', today.year))
    month = int(request.GET.get('month', today.month))

    transactions = Transaction.objects.filter(
        user=request.user,
        date__year=year,
        date__month=month
    ).select_related('category').order_by('-date')

    income_txns = transactions.filter(category__type='income')
    expense_txns = transactions.filter(category__type='expense')

    income_total = income_txns.aggregate(Sum('amount'))['amount__sum'] or 0
    expense_total = expense_txns.aggregate(Sum('amount'))['amount__sum'] or 0
    savings = income_total - expense_total

    return render(request, 'report.html', {
        'month': month,
        'year': year,
        'income': income_total,
        'expense': expense_total,
        'savings': savings,
        'transactions': transactions,
        'month_range': range(1, 13),
        'year_range': range(0000, today.year + 9000),
    })

@login_required
def budgets_view(request):
    today = date.today()
    selected_month = int(request.GET.get('month', today.month))
    selected_year = int(request.GET.get('year', today.year))

    budgets = Budget.objects.filter(user=request.user, month=selected_month, year=selected_year)
    form = BudgetForm(request.POST or None, initial={'month': selected_month, 'year': selected_year})
    
    # ✅ Filter categories by user and type=expense
    form.fields['category'].queryset = Category.objects.filter(user=request.user, type='expense')

    if request.method == 'POST' and form.is_valid():
        category = form.cleaned_data['category']
        amount = form.cleaned_data['amount']
        month = form.cleaned_data['month']
        year = form.cleaned_data['year']

        existing = Budget.objects.filter(user=request.user, category=category, month=month, year=year).first()

        if existing:
            messages.warning(request, f"Budget for {category.name} in {month}/{year} already exists.")
        else:
            budget = form.save(commit=False)
            budget.user = request.user
            budget.save()
            messages.success(request, "Budget saved successfully.")
            return redirect('budgets')

    expenses = Transaction.objects.filter(
        user=request.user,
        category__type='expense',
        date__year=selected_year,
        date__month=selected_month
    ).values('category').annotate(total_spent=Sum('amount'))

    spent_lookup = {item['category']: item['total_spent'] for item in expenses}

    budget_progress = []
    for budget in budgets:
        spent = spent_lookup.get(budget.category.id, 0)
        percent = (spent / budget.amount * 100) if budget.amount > 0 else 0

        if spent > budget.amount and not getattr(budget, 'alert_sent', False):
            subject = f"\U0001F6A8 Budget Exceeded: {budget.category.name}"
            message = (
                f"Hi {request.user.username},\n\n"
                f"You've exceeded your budget for {budget.category.name} in {budget.month}/{budget.year}.\n"
                f"Budget: ₹{budget.amount:.2f}\n"
                f"Spent: ₹{spent:.2f}\n\n"
                f"Please review your expenses."
            )
            send_mail(subject, message, None, [request.user.email])
            budget.alert_sent = True
            budget.save()

        budget_progress.append({
            'budget': budget,
            'spent': spent,
            'percent': round(percent, 2)
        })

    return render(request, 'budgets.html', {
        'form': form,
        'budget_progress': budget_progress,
        'month': selected_month,
        'year': selected_year,
        'month_range': range(1, 13),
        'year_range': range(0000, today.year + 9000),
    })