from rest_framework import serializers
from .models import Transaction, SavingsBox, SavingsTransaction
from django.contrib.auth import get_user_model
from decimal import Decimal
from datetime import datetime

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            password=validated_data['password']
        )
        return user

class SavingsTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavingsTransaction
        fields = ['id', 'amount', 'transaction_type', 'date', 'description']

class SavingsBoxSerializer(serializers.ModelSerializer):
    transactions = SavingsTransactionSerializer(many=True, read_only=True)
    earnings = serializers.SerializerMethodField()
    projections = serializers.SerializerMethodField()

    class Meta:
        model = SavingsBox
        fields = [
            'id', 'name', 'target_amount', 'current_amount', 
            'annual_interest_rate', 'start_date', 'target_date', 
            'description', 'earnings', 'projections', 'transactions'
        ]

    def get_earnings(self, obj):
        return float(obj.calculate_earnings())

    def get_projections(self, obj):
        return obj.get_projection()

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ['id', 'amount', 'category', 'description', 'date', 'type']
