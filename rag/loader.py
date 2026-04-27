import os
import pandas as pd

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

from docling.document_converter import DocumentConverter

from rag.config import DATA_PATH


# ===============================
# CONFIGURACIÓN
# ===============================

converter = DocumentConverter()

MIN_TEXT_LENGTH = 50  # mínimo para considerar útil un documento


# ===============================
# UTILIDADES
# ===============================

def clean_text(text: str) -> str:
    """Limpieza básica para mejorar embeddings"""
    if not text:
        return ""

    text = text.replace("\n", " ")
    text = text.replace("\t", " ")
    text = " ".join(text.split())  # elimina espacios duplicados

    return text.strip()


# ===============================
# LOADER PRINCIPAL
# ===============================

def load_all_documents():

    documents_by_product = {}

    for product_folder in os.listdir(DATA_PATH):

        product_path = os.path.join(DATA_PATH, product_folder)

        if not os.path.isdir(product_path):
            continue

        product_code = product_folder.upper()
        documents_by_product[product_code] = []

        print(f"\n📦 Procesando producto: {product_code}")

        for file in os.listdir(product_path):

            file_path = os.path.join(product_path, file)

            # ==========================
            # 📄 PDF (DOCLING + FALLBACK)
            # ==========================
            if file.lower().endswith(".pdf"):

                print(f"   📄 Leyendo PDF: {file}")

                text = ""

                # 🔥 1. Intentar con Docling
                try:
                    result = converter.convert(file_path)
                    text = result.document.text
                    text = clean_text(text)

                    if text:
                        print(f"      ✅ Docling OK ({len(text)} chars)")

                except Exception as e:
                    print(f"      ⚠️ Docling error: {e}")

                # 🔥 2. Fallback a PyPDFLoader
                if not text or len(text) < MIN_TEXT_LENGTH:
                    print(f"      🔁 Fallback PyPDFLoader")

                    try:
                        loader = PyPDFLoader(file_path)
                        pdf_docs = loader.load()

                        text = " ".join([
                            clean_text(doc.page_content)
                            for doc in pdf_docs
                            if doc.page_content
                        ])

                        print(f"      ✅ PyPDFLoader OK ({len(text)} chars)")

                    except Exception as e:
                        print(f"      ❌ Error PyPDFLoader: {e}")
                        text = ""

                # 🔥 3. Validación final
                if not text or len(text) < MIN_TEXT_LENGTH:
                    print(f"      ❌ PDF descartado (sin contenido útil)")
                    continue

                # 🔥 4. Crear documento
                documents_by_product[product_code].append(
                    Document(
                        page_content=f"Información del producto {product_code}. {text}",
                        metadata={
                            "producto": product_code,
                            "source": file,
                            "tipo_documento": "pdf",
                            "longitud": len(text)
                        }
                    )
                )

            # ==========================
            # 📊 EXCEL (BOM / estructura)
            # ==========================
            elif file.lower().endswith(".xlsx"):

                print(f"   📊 Leyendo Excel: {file}")

                try:
                    df = pd.read_excel(file_path)
                except Exception as e:
                    print(f"      ❌ Error leyendo Excel: {e}")
                    continue

                for _, row in df.iterrows():

                    nivel = row.get("Nivel")
                    padre = row.get("Padre")
                    codigo = row.get("MP")
                    descripcion = row.get("Descripción")
                    proceso = row.get("Proceso")
                    consumo = row.get("Consumo")
                    consumo_total = row.get("Consumo Total")

                    if pd.notna(descripcion):

                        texto = f"En el producto {product_code}, "

                        # 🔥 Clasificación de pieza
                        if pd.isna(padre):
                            tipo = "pieza comprada externamente"
                        else:
                            tipo = "pieza fabricada internamente"

                        if pd.notna(codigo):
                            texto += f"la pieza con código {codigo} "

                        texto += f"corresponde a {descripcion}. "
                        texto += f"Es una {tipo}. "

                        if pd.notna(nivel):
                            texto += f"Está en el nivel {nivel} de la estructura. "

                        if pd.notna(proceso):
                            texto += f"Su proceso es {proceso}. "

                        if pd.notna(consumo):
                            texto += f"Tiene un consumo unitario de {consumo}. "

                        if pd.notna(consumo_total):
                            texto += f"El consumo total requerido es {conso_total}. "

                        texto = clean_text(texto)

                        documents_by_product[product_code].append(
                            Document(
                                page_content=texto,
                                metadata={
                                    "producto": product_code,
                                    "source": file,
                                    "tipo_documento": "excel",
                                    "tipo_pieza": tipo
                                }
                            )
                        )

        # ==========================
        # DEBUG FINAL POR PRODUCTO
        # ==========================
        total_docs = len(documents_by_product[product_code])

        print(f"   📊 Total documentos generados: {total_docs}")

        if total_docs == 0:
            print(f"   ⚠️ Producto sin documentos útiles")

    return documents_by_product

    