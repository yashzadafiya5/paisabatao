from django.contrib import admin
from .models import UserProfile, Expense
# Register your models here.

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'monthly_income', 'estimated_monthly_spending', 'birthdate')
    
@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'type', 'description', 'created_at')