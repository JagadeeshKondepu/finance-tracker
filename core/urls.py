from django.urls import path, include
from .views import (
    budgets_view,
    dashboard_view,
    report_view,
    add_transaction,
    edit_transaction,
    delete_transaction,
    login_view,
    logout_view,
    register_view,
    TransactionViewSet,
    BudgetViewSet,
    CategoryViewSet,
)
from rest_framework.routers import DefaultRouter

# DRF Router setup with basename
router = DefaultRouter()
router.register('transactions', TransactionViewSet, basename='transaction')
router.register('budgets', BudgetViewSet, basename='budget')
router.register('categories', CategoryViewSet, basename='category')

urlpatterns = [
    # API Endpoints
    path('api/', include(router.urls)),

    # Auth routes
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('register/', register_view, name='register'),

    # App pages
    path('dashboard/', dashboard_view, name='dashboard'),
    path('report/', report_view, name='report'),
    path('add-transaction/', add_transaction, name='add_transaction'),
    path('edit-transaction/<int:txn_id>/', edit_transaction, name='edit_transaction'),
    path('delete-transaction/<int:txn_id>/', delete_transaction, name='delete_transaction'),
    path('budgets/', budgets_view, name='budgets'),
]
