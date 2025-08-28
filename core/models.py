from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _
from datetime import datetime
from decimal import Decimal
import math

class Transaction(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    date = models.DateTimeField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    type = models.CharField(max_length=20)  # 'incoming' o 'outgoing'
    category = models.CharField(max_length=50)
    merchant = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    source_id = models.CharField(max_length=100, blank=True)  # ID del correo o fuente
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']

class SavingsBox(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    target_amount = models.DecimalField(max_digits=12, decimal_places=2)
    current_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    annual_interest_rate = models.DecimalField(max_digits=5, decimal_places=2)  # en porcentaje
    start_date = models.DateTimeField(auto_now_add=True)
    target_date = models.DateTimeField(null=True, blank=True)
    description = models.TextField(blank=True)
    
    def calculate_earnings(self, end_date=None):
        """Calcula las ganancias hasta la fecha usando interés compuesto"""
        if end_date is None:
            end_date = datetime.now()
        
        # Calcular el tiempo transcurrido en años
        time_diff = end_date - self.start_date.replace(tzinfo=None)
        years = time_diff.days / 365.0
        
        # Calcular el interés compuesto
        rate = self.annual_interest_rate / Decimal('100')  # convertir a decimal
        earnings = self.current_amount * (Decimal(str(math.pow(1 + float(rate), years))) - 1)
        
        return earnings.quantize(Decimal('.01'))
    
    def get_projection(self, months=12):
        """Calcula proyecciones mensuales con interés compuesto"""
        projections = []
        monthly_rate = self.annual_interest_rate / Decimal('100') / 12
        amount = self.current_amount
        
        for i in range(months):
            interest = amount * monthly_rate
            amount += interest
            projections.append({
                'month': i + 1,
                'amount': float(amount.quantize(Decimal('.01'))),
                'interest_earned': float(interest.quantize(Decimal('.01')))
            })
        
        return projections

    class Meta:
        ordering = ['-current_amount']

class SavingsTransaction(models.Model):
    savings_box = models.ForeignKey(SavingsBox, related_name='transactions', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_type = models.CharField(max_length=20)  # 'deposit' o 'withdrawal'
    date = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-date']
