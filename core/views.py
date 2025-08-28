from rest_framework import viewsets, status, generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.decorators import action
from django.contrib.auth import get_user_model
from django.utils import timezone
from .serializers import (
    UserSerializer, TransactionSerializer, 
    SavingsBoxSerializer, SavingsTransactionSerializer
)
from .models import Transaction, SavingsBox, SavingsTransaction
from finance_app.agents.finance_agent_ai import FinanceAgent

User = get_user_model()

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (AllowAny,)
    serializer_class = UserSerializer

class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = (IsAuthenticated,)

    def get_object(self):
        return self.request.user

class SavingsBoxViewSet(viewsets.ModelViewSet):
    serializer_class = SavingsBoxSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return SavingsBox.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def deposit(self, request, pk=None):
        """Realizar un depósito en la caja de ahorro"""
        savings_box = self.get_object()
        
        try:
            amount = float(request.data.get('amount', 0))
            if amount <= 0:
                raise ValueError("El monto debe ser positivo")

            # Crear la transacción
            transaction = SavingsTransaction.objects.create(
                savings_box=savings_box,
                amount=amount,
                transaction_type='deposit',
                description=request.data.get('description', '')
            )

            # Actualizar el monto de la caja
            savings_box.current_amount += amount
            savings_box.save()

            # Calcular nueva información
            current_earnings = savings_box.calculate_earnings()
            progress = (savings_box.current_amount / savings_box.target_amount * 100) if savings_box.target_amount else 0

            return Response({
                'success': True,
                'current_amount': savings_box.current_amount,
                'earnings': current_earnings,
                'progress': progress,
                'transaction': SavingsTransactionSerializer(transaction).data
            })

        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def withdraw(self, request, pk=None):
        """Realizar un retiro de la caja de ahorro"""
        savings_box = self.get_object()
        
        try:
            amount = float(request.data.get('amount', 0))
            if amount <= 0:
                raise ValueError("El monto debe ser positivo")
            if amount > savings_box.current_amount:
                raise ValueError("Fondos insuficientes")

            # Crear la transacción
            transaction = SavingsTransaction.objects.create(
                savings_box=savings_box,
                amount=amount,
                transaction_type='withdrawal',
                description=request.data.get('description', '')
            )

            # Actualizar el monto de la caja
            savings_box.current_amount -= amount
            savings_box.save()

            return Response({
                'success': True,
                'current_amount': savings_box.current_amount,
                'transaction': SavingsTransactionSerializer(transaction).data
            })

        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def projection(self, request, pk=None):
        """Obtener proyecciones de la caja de ahorro"""
        savings_box = self.get_object()
        months = int(request.query_params.get('months', 12))
        
        projections = savings_box.get_projection(months)
        current_earnings = savings_box.calculate_earnings()
        progress = (savings_box.current_amount / savings_box.target_amount * 100) if savings_box.target_amount else 0

        return Response({
            'current_amount': savings_box.current_amount,
            'target_amount': savings_box.target_amount,
            'current_earnings': current_earnings,
            'progress': progress,
            'projections': projections
        })

class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = (IsAuthenticated,)

    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'])
    def summary(self, request):
        transactions = self.get_queryset()
        
        # Calcular totales de transacciones
        total_income = sum(t.amount for t in transactions if t.type == 'incoming')
        total_expenses = sum(t.amount for t in transactions if t.type == 'outgoing')
        balance = total_income - total_expenses
        
        # Obtener cajas de ahorro
        savings_boxes = SavingsBox.objects.filter(user=request.user)
        total_savings = sum(box.current_amount for box in savings_boxes)
        total_earnings = sum(box.calculate_earnings() for box in savings_boxes)
        
        return Response({
            'total_income': total_income,
            'total_expenses': total_expenses,
            'balance': balance,
            'total_savings': total_savings,
            'total_savings_earnings': total_earnings,
            'savings_boxes': [{
                'name': box.name,
                'current_amount': box.current_amount,
                'target_amount': box.target_amount,
                'earnings': box.calculate_earnings(),
                'progress': (box.current_amount / box.target_amount * 100) if box.target_amount else 0
            } for box in savings_boxes]
        })
        
    @action(detail=False, methods=['post'])
    def analyze(self, request):
        """Analiza las transacciones usando el agente de IA"""
        try:
            # Obtener la consulta o usar una por defecto
            query = request.data.get('query', 'Analiza mis transacciones y dame recomendaciones')
            
            # Obtener las transacciones del usuario
            transactions = self.get_queryset()
            if not transactions:
                return Response({
                    'error': 'No hay transacciones disponibles para analizar'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Convertir las transacciones a formato dict para el agente
            transactions_data = []
            for t in transactions:
                transactions_data.append({
                    'date': t.date.isoformat(),
                    'amount': float(t.amount),
                    'type': t.type,
                    'category': t.category,
                    'merchant': t.merchant
                })

            # Inicializar y usar el agente
            agent = FinanceAgent()
            analysis = agent.analyze(query, transactions_data)
            
            # Obtener información de ahorro
            savings_boxes = SavingsBox.objects.filter(user=request.user)
            savings_info = []
            for box in savings_boxes:
                savings_info.append({
                    'name': box.name,
                    'current_amount': float(box.current_amount),
                    'target_amount': float(box.target_amount),
                    'earnings': float(box.calculate_earnings()),
                    'projected_earnings': box.get_projection(months=3)
                })
            
            return Response({
                'query': query,
                'analysis': analysis,
                'savings': {
                    'total_saved': sum(box.current_amount for box in savings_boxes),
                    'total_earnings': sum(box.calculate_earnings() for box in savings_boxes),
                    'savings_boxes': savings_info
                }
            })
            
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
