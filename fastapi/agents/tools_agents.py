# finance_app/agents/sales_tools.py
from langchain.tools import tool
from finance_app.models import Product, Order, OrderItem
from finance_app.database import get_session

# Buscar productos en inventario
@tool("search_products", return_direct=False)
def search_products(query: str) -> str:
    """Busca productos en la base de datos por nombre o categoría."""
    with get_session() as session:
        products = session.query(Product).filter(Product.name.ilike(f"%{query}%")).all()
        if not products:
            return "No se encontraron productos."
        return [{"id": p.id, "name": p.name, "price": p.price} for p in products]

# Crear cotización simple
@tool("create_quote", return_direct=True)
def create_quote(product_id: int, quantity: int) -> str:
    """Crea una cotización de un producto con cierta cantidad."""
    with get_session() as session:
        product = session.get(Product, product_id)
        if not product:
            return f"Producto con id {product_id} no encontrado."
        total = product.price * quantity
        return {
            "product": product.name,
            "quantity": quantity,
            "unit_price": product.price,
            "total": total,
        }

# Registrar orden en la base de datos
@tool("create_order", return_direct=True)
def create_order(customer_id: int, items: list[dict]) -> str:
    """Crea una orden de compra para un cliente dado con una lista de items."""
    with get_session() as session:
        order = Order(customer_id=customer_id, total=0)
        session.add(order)
        session.flush()

        total = 0
        for item in items:
            product = session.get(Product, item["product_id"])
            if not product:
                continue
            subtotal = product.price * item["quantity"]
            order_item = OrderItem(order_id=order.id, product_id=product.id, quantity=item["quantity"], subtotal=subtotal)
            session.add(order_item)
            total += subtotal

        order.total = total
        session.commit()
        return f"Orden {order.id} creada con total {order.total}"
