from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Budget
from datetime import date


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ['category', 'amount', 'month', 'year']
        widgets = {
            'month': forms.Select(choices=[(i, i) for i in range(1, 13)]),
            'year': forms.Select(choices=[(i, i) for i in range(0000, date.today().year + 9000)]),
        }