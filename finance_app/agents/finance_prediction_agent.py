from typing import List, Dict
from datetime import datetime, timedelta
from decimal import Decimal
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import pandas as pd

class FinancePredictionAgent:
    def __init__(self):
        self.scaler = StandardScaler()
        self.anomaly_detector = IsolationForest(
            contamination=0.1,
            random_state=42
        )

    def prepare_data(self, transactions: List[Dict]) -> pd.DataFrame:
        """Prepara los datos para análisis"""
        df = pd.DataFrame(transactions)
        
        # Convertir fecha a datetime si no lo está
        if not pd.api.types.is_datetime64_any_dtype(df['date']):
            df['date'] = pd.to_datetime(df['date'])
            
        # Asegurarse que amount es numérico
        df['amount'] = pd.to_numeric(df['amount'])
        
        return df

    def detect_anomalies(self, transactions: List[Dict]) -> List[Dict]:
        """Detecta transacciones anómalas basadas en monto y patrones"""
        df = self.prepare_data(transactions)
        
        # Preparar características para detección
        features = df[['amount']].copy()
        self.scaler.fit(features)
        features_scaled = self.scaler.transform(features)
        
        # Detectar anomalías
        predictions = self.anomaly_detector.fit_predict(features_scaled)
        
        # Identificar transacciones anómalas
        anomalies = []
        for idx, is_anomaly in enumerate(predictions):
            if is_anomaly == -1:  # -1 indica anomalía
                anomalies.append({
                    **transactions[idx],
                    'reason': 'Monto inusual para esta categoría'
                })
                
        return anomalies

    def predict_future_expenses(self, transactions: List[Dict], months_ahead: int = 3) -> Dict:
        """Predice gastos futuros por categoría"""
        df = self.prepare_data(transactions)
        
        # Agrupar por categoría y mes
        monthly_by_category = df.groupby([
            pd.Grouper(key='date', freq='M'),
            'category'
        ])['amount'].sum().reset_index()
        
        predictions = {}
        for category in df['category'].unique():
            cat_data = monthly_by_category[monthly_by_category['category'] == category]
            
            if len(cat_data) >= 2:  # Necesitamos al menos 2 meses de datos
                # Calcular tendencia promedio
                amounts = cat_data['amount'].values
                avg_change = np.mean(np.diff(amounts))
                last_amount = amounts[-1]
                
                # Predecir siguientes meses
                predictions[category] = [
                    float(last_amount + avg_change * (i + 1))
                    for i in range(months_ahead)
                ]
            else:
                # Si no hay suficientes datos, usar el último valor conocido
                predictions[category] = [
                    float(cat_data['amount'].iloc[-1])
                    for _ in range(months_ahead)
                ]
        
        return predictions

    def suggest_budget(self, transactions: List[Dict]) -> Dict:
        """Sugiere un presupuesto basado en gastos históricos y mejores prácticas"""
        df = self.prepare_data(transactions)
        
        # Calcular gastos promedio mensuales por categoría
        monthly_avg = df.groupby('category')['amount'].agg([
            'mean', 'std', 'count'
        ]).reset_index()
        
        # Reglas para sugerir presupuestos
        BUDGET_RULES = {
            'Vivienda': 0.30,  # 30% del total
            'Alimentación': 0.15,
            'Transporte': 0.10,
            'Servicios': 0.10,
            'Ahorro': 0.20,
            'Otros': 0.15
        }
        
        # Calcular gasto total mensual promedio
        total_monthly = monthly_avg['mean'].sum()
        
        budget_suggestions = {}
        for category in df['category'].unique():
            current_avg = monthly_avg[monthly_avg['category'] == category]['mean'].iloc[0]
            
            # Determinar el porcentaje sugerido para la categoría
            suggested_pct = BUDGET_RULES.get(category, 0.05)  # 5% por defecto
            suggested_amount = total_monthly * suggested_pct
            
            # Comparar con el gasto actual
            diff_pct = (current_avg - suggested_amount) / suggested_amount * 100
            
            budget_suggestions[category] = {
                'current_average': float(current_avg),
                'suggested_amount': float(suggested_amount),
                'difference_percent': float(diff_pct),
                'recommendation': self._get_budget_recommendation(category, diff_pct)
            }
        
        return budget_suggestions

    def _get_budget_recommendation(self, category: str, diff_percent: float) -> str:
        """Genera recomendaciones basadas en la diferencia con el presupuesto sugerido"""
        if diff_percent > 20:
            return f"Considere reducir los gastos en {category}. Está gastando un {diff_percent:.1f}% más de lo recomendado."
        elif diff_percent < -20:
            return f"Buen trabajo en {category}. Está gastando menos de lo presupuestado."
        else:
            return f"Sus gastos en {category} están dentro de lo recomendado."

    def get_saving_opportunities(self, transactions: List[Dict]) -> List[Dict]:
        """Identifica oportunidades específicas de ahorro"""
        df = self.prepare_data(transactions)
        opportunities = []

        # Detectar gastos frecuentes en la misma categoría/comercio
        frequent_expenses = df.groupby(['category', 'merchant']).agg({
            'amount': ['count', 'mean', 'sum'],
            'date': ['min', 'max']
        }).reset_index()
        
        for _, row in frequent_expenses.iterrows():
            category, merchant = row['category'], row['merchant']
            count = row['amount']['count']
            avg_amount = row['amount']['mean']
            total_amount = row['amount']['sum']
            
            # Si hay gastos frecuentes en el mismo lugar
            if count >= 3:  # al menos 3 transacciones
                opportunities.append({
                    'category': category,
                    'merchant': merchant,
                    'frequency': int(count),
                    'average_amount': float(avg_amount),
                    'total_amount': float(total_amount),
                    'suggestion': self._generate_saving_suggestion(
                        category, merchant, count, avg_amount
                    )
                })
        
        return opportunities

    def _generate_saving_suggestion(
        self, category: str, merchant: str, frequency: int, avg_amount: float
    ) -> str:
        """Genera sugerencias específicas de ahorro"""
        if category == 'Alimentación' and frequency > 5:
            return f"Considere preparar comida en casa. Gasta aproximadamente ${avg_amount:.2f} en {merchant} frecuentemente."
        elif category == 'Transporte' and frequency > 10:
            return f"Evalúe opciones de transporte mensual o semanal en lugar de pagos individuales en {merchant}."
        elif category == 'Entretenimiento' and frequency > 3:
            return f"Busque planes o suscripciones que puedan reducir el costo en {merchant}."
        elif category == 'Servicios' and avg_amount > 100000:
            return f"Compare proveedores de servicios. El gasto en {merchant} parece alto."
            
        return f"Analice si puede reducir la frecuencia de gastos en {merchant}."
