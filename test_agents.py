from datetime import datetime, timedelta
from dotenv import load_dotenv
from finance_app.agent.finance_agent_ai import FinanceAgent
from finance_app.agent.finance_prediction_agent import FinancePredictionAgent
from finance_app.agent.finance_recommendation_agent import FinanceRecommendationAgent

def test_agents():
    # Cargar variables de entorno
    load_dotenv()
    
    # Crear instancias de los agentes
    finance_agent = FinanceAgent(model_name="gemma:3b")  # Especificamos el modelo gemma:3b
    prediction_agent = FinancePredictionAgent()
    recommendation_agent = FinanceRecommendationAgent()
    
    # Datos de ejemplo - transacciones de un mes
    transactions = [
        {
            "date": datetime.now() - timedelta(days=1),
            "amount": 150000,
            "type": "outgoing",
            "category": "Alimentación",
            "merchant": "Éxito",
            "description": "Compras del mes"
        },
        {
            "date": datetime.now() - timedelta(days=2),
            "amount": 50000,
            "type": "outgoing",
            "category": "Transporte",
            "merchant": "Uber",
            "description": "Viajes de la semana"
        },
        {
            "date": datetime.now() - timedelta(days=3),
            "amount": 2500000,
            "type": "incoming",
            "category": "Ingresos",
            "merchant": "Empresa XYZ",
            "description": "Salario mensual"
        },
        {
            "date": datetime.now() - timedelta(days=5),
            "amount": 200000,
            "type": "outgoing",
            "category": "Entretenimiento",
            "merchant": "Cinema",
            "description": "Salida fin de semana"
        },
        {
            "date": datetime.now() - timedelta(days=7),
            "amount": 800000,
            "type": "outgoing",
            "category": "Vivienda",
            "merchant": "Inmobiliaria ABC",
            "description": "Arriendo mensual"
        },
        {
            "date": datetime.now() - timedelta(days=10),
            "amount": 120000,
            "type": "outgoing",
            "category": "Servicios",
            "merchant": "EPM",
            "description": "Servicios públicos"
        },
        {
            "date": datetime.now() - timedelta(days=15),
            "amount": 300000,
            "type": "outgoing",
            "category": "Alimentación",
            "merchant": "Restaurantes",
            "description": "Comidas fuera"
        }
    ]
    
    if transactions:
        print("\n=== Análisis de Transacciones ===")
        
        # Análisis con el agente IA
        print("\nAnálisis general:")
        analysis = finance_agent.analyze(
            "Analiza los patrones de gasto y sugiere mejoras",
            transactions
        )
        print(analysis)
        
        # Detección de anomalías
        print("\nDetección de anomalías:")
        anomalies = prediction_agent.detect_anomalies(transactions)
        if anomalies:
            print("Se detectaron las siguientes anomalías:")
            for anomaly in anomalies:
                print(f"- {anomaly['date']}: ${anomaly['amount']} en {anomaly['merchant']}")
        else:
            print("No se detectaron transacciones anómalas")
        
        # Proyecciones
        print("\nProyecciones financieras:")
        projections = prediction_agent.predict_future_expenses(transactions)
        for category, amounts in projections.items():
            print(f"\n{category}:")
            for i, amount in enumerate(amounts, 1):
                print(f"Mes {i}: ${amount:,.2f}")
        
        # Recomendaciones
        print("\nRecomendaciones personalizadas:")
        distribution = recommendation_agent.analyze_spending_distribution(transactions)
        for category, data in distribution.items():
            print(f"\n{category}:")
            print(f"Porcentaje actual: {data['current_percentage']:.1f}%")
            print(f"Rango recomendado: {data['recommended_range'][0]}-{data['recommended_range'][1]}%")
            print(f"Recomendación: {data['recommendation']}")
        
        # Sugerencias de ahorro
        print("\nMetas de ahorro sugeridas:")
        saving_goals = recommendation_agent.suggest_saving_goals(transactions)
        print(f"Capacidad de ahorro mensual: ${saving_goals['saving_capacity']:,.2f}")
        for goal_name, goal_data in saving_goals['goals'].items():
            print(f"\n{goal_data['name']}:")
            print(f"Meta: ${goal_data['target']:,.2f}")
            print(f"Contribución mensual sugerida: ${goal_data['monthly_contribution']:,.2f}")
            print(f"Prioridad: {goal_data['priority']}")
    
    print("=== Fin de las pruebas ===\n")

if __name__ == "__main__":
    test_agents()
