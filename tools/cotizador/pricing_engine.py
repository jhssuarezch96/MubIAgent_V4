from tools.buscador_productos.product_db import ProductDB


class PricingEngine:

    def __init__(self):

        self.db = ProductDB()


    def calculate(self, product_code, quantity, currency="COP", discount=10):

        product = self.db.get_product(p["codigo"])

        if not product:
            return None

        unit_price = product[currency]

        subtotal = unit_price * quantity

        discount_value = subtotal * (discount / 100)

        total = subtotal - discount_value

        return {
            "codigo": product["codigo"],
            "modelo": product["modelo"],
            "descripcion": product["descripcion"],
            "cantidad": quantity,
            "precio_descuento": unit_price,
            "subtotal": subtotal,
            "descuento": discount_value,
            "total": total
        }