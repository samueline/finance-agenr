import ast
import json
from typing import List, Dict
import logging
from datetime import datetime

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# LangChain imports
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.tools import Tool
from langchain.prompts import PromptTemplate
from langchain_ollama import OllamaLLM

class FinanceAgent:
    def __init__(self, model_name: str = "gemma3:1b"):
        """
        Inicializa el agente financiero con un modelo local de Ollama
        Args:
            model_name: Nombre del modelo a usar (default: gemma3:1b)
        """
        self.llm = OllamaLLM(model=model_name, temperature=0)
        self.tools = self._create_tools()
        self.agent_executor = self._create_agent()
    
    def _create_tools(self) -> List[Tool]:
        """Crear herramientas que el agente puede usar"""
        return [
            Tool(
                name="analyze_spending_patterns",
                func=self._analyze_spending_patterns,
                description="Analiza patrones de gasto en las transacciones"
            ),
            Tool(
                name="identify_money_leaks",
                func=self._identify_money_leaks,
                description="Identifica posibles fugas de dinero"
            ),
            Tool(
                name="make_projections",
                func=self._make_projections,
                description="Hace proyecciones financieras"
            )
        ]
       
    
    def _create_agent(self) -> AgentExecutor:
        """Crear el agente con estructura ReAct"""
        prompt = PromptTemplate.from_template(
            """Eres un agente financiero experto que analiza transacciones. RESPONDE EN ESPAÑOL.

            Tienes acceso a estas herramientas:
            {tools}

            Lista de nombres de herramientas disponibles:
            {tool_names}

            SIGUE ESTE FORMATO EXACTO:

            Question: la pregunta inicial
            Thought: pienso sobre qué necesito analizar
            Action: [nombre de la herramienta]
            Action Input: {transactions}
            Observation: [resultado de la herramienta]
            Thought: analizo el resultado y decido si necesito más información
            Action: [siguiente herramienta si es necesario]
            Action Input: {transactions}
            Observation: [resultado]
            Thought: ya tengo suficiente información
            Final Answer: [conclusión y recomendaciones]

            REGLAS:
            1. SIEMPRE usa una herramienta antes de dar una respuesta final
            2. SIEMPRE incluye Action Input después de Action
            3. TODAS las respuestas en ESPAÑOL

            Question: {input}
            {agent_scratchpad}""" 
        )

        # Crear el agente
        agent = create_react_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )

        return AgentExecutor.from_agent_and_tools(
            agent=agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=3
        )
    
    def _analyze_spending_patterns(self, transactions: List[Dict]) -> str:
        """Analiza patrones en las transacciones"""
        try:
            print("ooy " + transactions)
            if isinstance(transactions, str):
                try:
                    transactions = json.loads(transactions)
                except Exception:
                    transactions = ast.literal_eval(transactions)  # Si es dict/lista de Python
            # Análisis por categoría
            categories = {}
            merchants = {}
            total_spent = 0
         
            for t in transactions:
                
                if t['type'] == 'outgoing':
                    amount = float(t['amount'])
                    category = t['category']
                    merchant = t['merchant']
                    
                    # Sumar por categoría
                    categories[category] = categories.get(category, 0) + amount
                    
                    # Sumar por comercio
                    merchants[merchant] = merchants.get(merchant, 0) + amount
                    
                    total_spent += amount

            # Ordenar categorías y comercios por monto
            top_categories = sorted(categories.items(), key=lambda x: x[1], reverse=True)[:3]
            top_merchants = sorted(merchants.items(), key=lambda x: x[1], reverse=True)[:3]

            # Formatear respuesta
            response = "Análisis de patrones de gasto:\n\n"
            
            response += "Top 3 categorías de gasto:\n"
            for cat, amount in top_categories:
                percentage = (amount / total_spent) * 100
                response += f"- {cat}: ${amount:,.2f} ({percentage:.1f}% del total)\n"
            
            response += "\nTop 3 comercios con más gastos:\n"
            for merch, amount in top_merchants:
                percentage = (amount / total_spent) * 100
                response += f"- {merch}: ${amount:,.2f} ({percentage:.1f}% del total)\n"
            
            return response
            
        except Exception as e:
            logger.error(f"Error en analyze_spending_patterns: {str(e)}", exc_info=True)
            return "No se pudieron analizar los patrones de gasto debido a un error."
    
    def _identify_money_leaks(self, transactions: List[Dict]) -> str:
        """Identifica posibles fugas de dinero"""
        try:
            # Agrupar transacciones por comercio y categoría
            merchant_freq = {}
            category_totals = {}
            
            for t in transactions:
                if t['type'] == 'outgoing':
                    amount = float(t['amount'])
                    merchant = t['merchant']
                    category = t['category']
                    
                    # Contador de frecuencia por comercio
                    if merchant not in merchant_freq:
                        merchant_freq[merchant] = {'count': 0, 'total': 0, 'category': category}
                    merchant_freq[merchant]['count'] += 1
                    merchant_freq[merchant]['total'] += amount
                    
                    # Totales por categoría
                    category_totals[category] = category_totals.get(category, 0) + amount

            # Identificar posibles fugas
            leaks = []
            
            # Analizar comercios frecuentes
            for merchant, data in merchant_freq.items():
                if data['count'] >= 3:  # Más de 3 transacciones
                    avg_amount = data['total'] / data['count']
                    category = data['category']
                    
                    leak = {
                        'merchant': merchant,
                        'frequency': data['count'],
                        'total': data['total'],
                        'average': avg_amount,
                        'category': category,
                        'suggestion': self._generate_leak_suggestion(category, merchant, data['count'], avg_amount)
                    }
                    leaks.append(leak)

            # Formatear respuesta
            response = "Análisis de posibles fugas de dinero:\n\n"
            
            if not leaks:
                response += "No se identificaron patrones de gasto que sugieran fugas significativas.\n"
            else:
                for leak in sorted(leaks, key=lambda x: x['total'], reverse=True):
                    response += f"📍 {leak['merchant']} ({leak['category']}):\n"
                    response += f"   - Frecuencia: {leak['frequency']} veces\n"
                    response += f"   - Gasto total: ${leak['total']:,.2f}\n"
                    response += f"   - Promedio por transacción: ${leak['average']:,.2f}\n"
                    response += f"   - Sugerencia: {leak['suggestion']}\n\n"

            return response
            
        except Exception as e:
            print(f"Error en identify_money_leaks: {str(e)}")
            return "No se pudieron identificar fugas de dinero debido a un error."
            
    def _generate_leak_suggestion(self, category: str, merchant: str, frequency: int, avg_amount: float) -> str:
        """Genera sugerencias específicas para reducir gastos"""
        if category == "Alimentación":
            if frequency > 5:
                return "Considere preparar más comidas en casa para reducir gastos en restaurantes."
            return "Busque ofertas y compare precios entre diferentes establecimientos."
            
        elif category == "Entretenimiento":
            return "Busque alternativas de entretenimiento más económicas o aproveche descuentos y promociones."
            
        elif category == "Transporte":
            if frequency > 10:
                return "Evalúe opciones de transporte mensual o semanal que puedan resultar más económicas."
            return "Compare diferentes opciones de transporte y sus costos."
            
        elif category == "Servicios":
            return "Compare proveedores y busque planes que se ajusten mejor a sus necesidades."
            
        return f"Analice si puede reducir la frecuencia de gastos en {merchant} o buscar alternativas más económicas."
    
    def _make_projections(self, transactions: List[Dict]) -> str:
        """Hace proyecciones financieras"""
        try:
            # Agrupar transacciones por categoría
            categories = {}
            for t in transactions:
                if t['type'] == 'outgoing':
                    amount = float(t['amount'])
                    category = t['category']
                    if category not in categories:
                        categories[category] = []
                    categories[category].append(amount)

            # Calcular proyecciones
            projections = {}
            total_monthly = 0
            
            for category, amounts in categories.items():
                avg_amount = sum(amounts) / len(amounts)
                # Proyectar un incremento del 5% mensual
                three_month_projection = [
                    avg_amount * (1 + 0.05) ** i
                    for i in range(3)
                ]
                projections[category] = {
                    'actual_average': avg_amount,
                    'projected': three_month_projection,
                    'potential_savings': avg_amount * 0.15  # Estimado de ahorro potencial
                }
                total_monthly += avg_amount

            # Formatear respuesta
            response = "Proyecciones financieras para los próximos 3 meses:\n\n"
            
            # Proyecciones por categoría
            response += "Proyecciones por categoría:\n"
            for category, data in projections.items():
                response += f"\n📊 {category}:\n"
                response += f"   - Gasto mensual actual: ${data['actual_average']:,.2f}\n"
                response += "   - Proyección a 3 meses:\n"
                for i, amount in enumerate(data['projected'], 1):
                    response += f"     Mes {i}: ${amount:,.2f}\n"
                response += f"   - Ahorro potencial mensual: ${data['potential_savings']:,.2f}\n"

            # Resumen y recomendaciones
            response += "\nRecomendaciones de ahorro:\n"
            for category, data in projections.items():
                if data['potential_savings'] > 100:
                    response += f"- {category}: Potencial de ahorro de ${data['potential_savings']:,.2f} "
                    response += "mensuales ajustando hábitos de consumo.\n"

            return response
            
        except Exception as e:
            print(f"Error en make_projections: {str(e)}")
            return "No se pudieron generar las proyecciones debido a un error."
    
    def analyze(self, query: str, transactions: List[Dict]) -> str:
        """Punto de entrada principal para consultas al agente"""
        try:
            if not transactions:
                return "No hay transacciones para analizar."

            # Formatear transacciones
            transactions_str = str(transactions)
            
            # Invocar al agente
            logger.info(f"Procesando consulta: {query}")
            result = self.agent_executor.invoke({
                "input": query,
                "transactions": transactions_str
            })
            
            logger.info(f"Resultado: {result}")
            return result["output"]
            
        except Exception as e:
            logger.error(f"Error durante el análisis: {str(e)}", exc_info=True)
            return f"Error al procesar la consulta: {str(e)}"
