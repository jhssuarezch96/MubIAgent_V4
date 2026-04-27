import pandas as pd
import os

PRODUCTS_FILE = "data/products.xlsx"

class ProductDB:
    def __init__(self):
        if os.path.exists(PRODUCTS_FILE):
            self.df = pd.read_excel(PRODUCTS_FILE)
        else:
            self.df = pd.DataFrame(columns=["codigo", "descripcion", "precio"])

    def search(self, query: str) -> list[dict]:
        mask = self.df.apply(
            lambda row: query.lower() in str(row).lower(), axis=1
        )
        return self.df[mask].to_dict(orient="records")