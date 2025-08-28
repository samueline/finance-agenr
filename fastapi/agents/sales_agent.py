# finance_app/agents/sales_agent.py
from langchain_ollama import OllamaLLM
from langchain.agents import initialize_agent, AgentType
from finance_app.agents.sales_tools import search_products, create_quote, create_order

class SalesAgent:
    def __init__(self):
        self.llm = OllamaLLM(
            model="gemma3:1B",  # o el que quieras (puedes cambiarlo por Ollama si prefieres local)
            temperature=0,
        )

        self.tools = [search_products, create_quote, create_order]

        self.agent = initialize_agent(
            tools=self.tools,
            llm=self.llm,
            agent=AgentType.CHAT_ZERO_SHOT_REACT_DESCRIPTION,
            verbose=True,
        )

    def handle_request(self, query: str) -> str:
        """Procesa la solicitud del usuario usando el agente de ventas."""
        return self.agent.run(query)
