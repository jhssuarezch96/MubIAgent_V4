import os
import re
from docling.document_converter import DocumentConverter
from langchain_core.documents import Document

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data")

# Carpetas a ignorar dentro de data/productos/
SKIP_FOLDERS = {"embeddings", "vectorstore", "products.xlsx", ".DS_Store", "__pycache__"}
converter = DocumentConverter()


def load_all_documents() -> dict:
    documents_by_product = {}

    for product_code in os.listdir(DATA_PATH):

        if product_code in SKIP_FOLDERS:
            continue

        product_folder = os.path.join(DATA_PATH, product_code)

        if not os.path.isdir(product_folder):
            continue

        print(f"\n📁 Procesando: {product_code}")
        docs = []

        for file in os.listdir(product_folder):

            if not file.endswith(".pdf"):
                continue

            file_path = os.path.join(product_folder, file)

            try:
                result    = converter.convert(file_path)
                full_text = result.document.export_to_markdown()

                if not full_text.strip():
                    print(f"  ⚠️  {file} vacío, omitiendo.")
                    continue

                sections = _split_by_headers(full_text)

                for i, section in enumerate(sections):
                    if section.strip():
                        docs.append(Document(
                            page_content=section.strip(),
                            metadata={
                                "source":        file,
                                "product":       product_code,
                                "section_index": i
                            }
                        ))

                print(f"  ✅ {file} → {len(sections)} secciones")

            except Exception as e:
                print(f"  ❌ Error en {file}: {e}")
                continue

        if docs:
            documents_by_product[product_code] = docs
            print(f"📦 {product_code}: {len(docs)} chunks listos")
        else:
            print(f"⚠️  {product_code}: sin documentos válidos")

    return documents_by_product


def _split_by_headers(markdown_text: str) -> list[str]:
    """
    Divide el markdown por encabezados.
    Si el PDF no tiene encabezados, divide por bloques de texto
    para no perder contenido.
    """
    # Intentar dividir por encabezados markdown
    sections = re.split(r'\n(?=#{1,3} )', markdown_text)

    # ✅ Si solo hay 1 sección, el PDF no tiene encabezados
    # → dividir por párrafos dobles para no perder info
    if len(sections) <= 1:
        sections = re.split(r'\n{2,}', markdown_text)

    # ✅ Bajar el umbral a 30 chars para no perder datos técnicos cortos
    return [s.strip() for s in sections if len(s.strip()) > 15]