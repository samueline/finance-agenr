from typing import List, Dict, Optional
from datetime import datetime, timedelta
from decimal import Decimal

class FinanceRecommendationAgent:
    # Porcentajes recomendados de gastos por categoría
    RECOMMENDED_PERCENTAGES = {
        'Vivienda': (25, 35),  # (mínimo%, máximo%)
        'Alimentación': (10, 15),
        'Transporte': (10, 15),
        'Servicios': (5, 10),
        'Entretenimiento': (5, 10),
        'Ahorro': (20, 30),
        'Salud': (5, 10),
        'Educación': (5, 15),
        'Otros': (5, 10)
    }

    def __init__(self):
        self.tips_database = self._initialize_tips()

    def _initialize_tips(self) -> Dict:
        """Inicializa la base de datos de consejos financieros"""
        return {
            'Vivienda': [
                "Considera compartir gastos de vivienda con compañeros",
                "Evalúa refinanciar tu hipoteca si las tasas han bajado",
                "Optimiza el consumo de servicios públicos",
            ],
            'Alimentación': [
                "Planifica las comidas semanalmente",
                "Compra alimentos en temporada",
                "Prepara comidas en casa en lugar de comer fuera",
            ],
            'Transporte': [
                "Considera opciones de transporte público",
                "Evalúa planes de transporte mensuales vs pagos diarios",
                "Comparte viajes cuando sea posible",
            ],
            'Servicios': [
                "Revisa y compara proveedores de servicios anualmente",
                "Optimiza planes de telefonía y internet",
                "Considera alternativas de energía eficiente",
            ],
            'Entretenimiento': [
                "Busca actividades gratuitas en tu ciudad",
                "Aprovecha descuentos y promociones",
                "Comparte suscripciones de streaming con familia",
            ],
            'General': [
                "Establece un fondo de emergencia",
                "Automatiza tus ahorros",
                "Revisa y cancela suscripciones no utilizadas",
            ]
        }

    def analyze_spending_distribution(self, transactions: List[Dict]) -> Dict:
        """Analiza la distribución de gastos y compara con los porcentajes recomendados"""
        # Calcular total de gastos
        total_expenses = sum(
            t['amount'] for t in transactions 
            if t['type'] == 'outgoing'
        )
        
        # Calcular porcentajes por categoría
        distribution = {}
        for category in self.RECOMMENDED_PERCENTAGES.keys():
            category_expenses = sum(
                t['amount'] for t in transactions 
                if t['type'] == 'outgoing' and t['category'] == category
            )
            current_percentage = (category_expenses / total_expenses * 100) if total_expenses else 0
            
            min_rec, max_rec = self.RECOMMENDED_PERCENTAGES.get(category, (0, 0))
            
            distribution[category] = {
                'current_percentage': float(current_percentage),
                'recommended_range': (min_rec, max_rec),
                'status': self._get_status(current_percentage, min_rec, max_rec),
                'recommendation': self._get_distribution_recommendation(
                    category, current_percentage, min_rec, max_rec
                )
            }
            
        return distribution

    def _get_status(self, current: float, min_rec: float, max_rec: float) -> str:
        """Determina el estado de una categoría de gasto"""
        if current < min_rec:
            return 'below'
        elif current > max_rec:
            return 'above'
        return 'optimal'

    def _get_distribution_recommendation(
        self, category: str, current: float, min_rec: float, max_rec: float
    ) -> str:
        """Genera una recomendación basada en la distribución de gastos"""
        if current < min_rec:
            diff = min_rec - current
            if category == 'Ahorro':
                return f"Intenta aumentar tu ahorro en un {diff:.1f}% para alcanzar el mínimo recomendado."
            return f"Tus gastos en {category} están por debajo de lo recomendado. Evalúa si esto es sostenible."
        
        elif current > max_rec:
            diff = current - max_rec
            return f"Considera reducir tus gastos en {category} en un {diff:.1f}% para ajustarte al máximo recomendado."
        
        return f"¡Excelente! Tus gastos en {category} están dentro del rango recomendado."

    def get_personalized_tips(self, transactions: List[Dict], num_tips: int = 3) -> List[str]:
        """Genera consejos personalizados basados en el análisis de transacciones"""
        distribution = self.analyze_spending_distribution(transactions)
        tips = []
        
        # Priorizar categorías con gastos por encima del máximo recomendado
        problem_categories = [
            cat for cat, data in distribution.items()
            if data['status'] == 'above'
        ]
        
        for category in problem_categories:
            if category in self.tips_database:
                tips.extend(self.tips_database[category])
        
        # Agregar consejos generales si no hay suficientes específicos
        if len(tips) < num_tips:
            tips.extend(self.tips_database['General'])
        
        return tips[:num_tips]

    def suggest_saving_goals(self, transactions: List[Dict]) -> Dict:
        """Sugiere metas de ahorro basadas en los patrones de gasto"""
        # Calcular ingreso mensual promedio
        income = [t['amount'] for t in transactions if t['type'] == 'incoming']
        avg_monthly_income = sum(income) / len(income) if income else 0
        
        # Calcular gasto mensual promedio
        expenses = [t['amount'] for t in transactions if t['type'] == 'outgoing']
        avg_monthly_expenses = sum(expenses) / len(expenses) if expenses else 0
        
        # Calcular capacidad de ahorro
        saving_capacity = avg_monthly_income - avg_monthly_expenses
        
        goals = {
            'emergency_fund': {
                'name': 'Fondo de Emergencia',
                'target': float(avg_monthly_expenses * 6),  # 6 meses de gastos
                'monthly_contribution': float(saving_capacity * 0.5),  # 50% de la capacidad de ahorro
                'priority': 'Alta',
                'description': 'Tener un fondo para emergencias equivalente a 6 meses de gastos'
            },
            'short_term': {
                'name': 'Meta a Corto Plazo',
                'target': float(avg_monthly_income * 3),
                'monthly_contribution': float(saving_capacity * 0.3),
                'priority': 'Media',
                'description': 'Ahorro para gastos o proyectos a corto plazo'
            },
            'long_term': {
                'name': 'Inversión a Largo Plazo',
                'target': float(avg_monthly_income * 12),
                'monthly_contribution': float(saving_capacity * 0.2),
                'priority': 'Media',
                'description': 'Fondo para inversiones o metas a largo plazo'
            }
        }
        
        return {
            'saving_capacity': float(saving_capacity),
            'goals': goals
        }

    def get_debt_recommendations(self, transactions: List[Dict]) -> Optional[Dict]:
        """Analiza y recomienda estrategias para manejo de deudas"""
        # Identificar transacciones relacionadas con deudas
        debt_payments = [
            t for t in transactions 
            if t['type'] == 'outgoing' and 
            any(word in t.get('description', '').lower() 
                for word in ['cuota', 'crédito', 'préstamo', 'tarjeta'])
        ]
        
        if not debt_payments:
            return None
            
        # Calcular indicadores de deuda
        total_debt_payments = sum(t['amount'] for t in debt_payments)
        monthly_income = sum(
            t['amount'] for t in transactions 
            if t['type'] == 'incoming'
        ) / len(set(t['date'].month for t in transactions))
        
        debt_ratio = total_debt_payments / monthly_income
        
        recommendations = {
            'debt_to_income_ratio': float(debt_ratio),
            'status': 'Alto' if debt_ratio > 0.4 else 'Moderado' if debt_ratio > 0.3 else 'Saludable',
            'recommendations': []
        }
        
        if debt_ratio > 0.4:
            recommendations['recommendations'].extend([
                "Considera consolidar tus deudas para reducir intereses",
                "Prioriza el pago de deudas con mayor tasa de interés",
                "Evalúa la posibilidad de refinanciar tus deudas"
            ])
        elif debt_ratio > 0.3:
            recommendations['recommendations'].extend([
                "Evita adquirir nuevas deudas",
                "Crea un plan para reducir deudas existentes",
                "Aumenta los pagos a deudas cuando sea posible"
            ])
        else:
            recommendations['recommendations'].extend([
                "Mantén el buen manejo de tus deudas",
                "Considera ahorrar el excedente",
                "Evalúa oportunidades de inversión"
            ])
            
        return recommendations
