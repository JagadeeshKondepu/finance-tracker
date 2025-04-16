from .models import Category
from django.core.mail import send_mail

def create_default_categories(user):
    default_categories = [
        ("Salary", "income"),
        ("Freelance", "income"),
        ("Investments", "income"),
        ("Groceries", "expense"),
        ("Rent", "expense"),
        ("Utilities", "expense"),
        ("Entertainment", "expense"),
    ]

    for name, type_ in default_categories:
        Category.objects.create(name=name, type=type_, user=user)
def send_budget_overrun_email(user_email, category_name, month, year, spent, limit):
    subject = f"[Finance Tracker] Budget Overrun Alert for {category_name}"
    message = (
        f"You've exceeded your budget for {category_name} in {month}/{year}.\n"
        f"Budget: ₹{limit:.2f}\nSpent: ₹{spent:.2f}\n\n"
        "Consider adjusting your budget or tracking your expenses more closely."
    )
    send_mail(subject, message, None, [user_email])