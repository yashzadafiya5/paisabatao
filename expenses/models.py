from django.db import models
from django.contrib.auth.models import User

class Expense(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    type = models.CharField(max_length=10, choices=[('Debit', 'Debit'), ('Credit', 'Credit')])
    category = models.CharField(max_length=20)
    payment_mode = models.CharField(max_length=20)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.type} ₹{self.amount} ({self.category})"


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    monthly_income = models.FloatField(default=0)
    estimated_monthly_spending = models.FloatField(default=0)
    birthdate = models.DateField(null=True, blank=True)
    
    def age(self):
        from datetime import date
        if self.birthdate:
            today = date.today()
            age_ = today.year - self.birthdate.year - ((today.month, today.day) < (self.birthdate.month, self.birthdate.day))
            return age_
        return None

    def __str__(self):
        return f"Profile of {self.user.username}"