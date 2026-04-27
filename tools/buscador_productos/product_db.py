import pandas as pd


class ProductDB:

    def __init__(self):

        self.file = "data/products.xlsx"

        self.df = pd.read_excel(self.file)

        # Normalizar columnas
        self.df.columns = self.df.columns.str.lower()

        # normalizar códigos
        self.df["codigo"] = self.df["codigo"].astype(str).str.strip().str.upper()


    def get_product(self, code):

        code = str(code).strip().upper()

        product = self.df[self.df["codigo"] == code]

        if product.empty:
            return None

        return product.iloc[0].to_dict()


    # 🔎 BUSCADOR DE PRODUCTOS
    def search(self, query):

        query = query.lower()

        results = self.df[
            self.df["modelo"].str.lower().str.contains(query, na=False) |
            self.df["descripcion"].str.lower().str.contains(query, na=False) |
            self.df["codigo"].astype(str).str.contains(query, na=False)
        ]

        return results.to_dict(orient="records")