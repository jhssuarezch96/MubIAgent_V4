import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from rag.loader_docling import load_all_documents

BASE_DIR         = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTORSTORE_PATH = os.path.join(BASE_DIR, "data", "vectorstore")
EMBED_MODEL      = "nomic-embed-text"

embeddings = OllamaEmbeddings(model=EMBED_MODEL)

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150,
    separators=["\n\n", "\n", " "],  # quitar "." — parte tablas y listas técnicas
)

def build_index():
    print("📚 Cargando documentos...")
    documents_by_product = load_all_documents()

    if not documents_by_product:
        print("❌ No se encontraron documentos.")
        return

    all_chunks = []

    for product_code, docs in documents_by_product.items():
        chunks = text_splitter.split_documents(docs)

        # ✅ Asegurar que cada chunk tiene el product_code en metadata
        for chunk in chunks:
            chunk.metadata["product"] = product_code

        all_chunks.extend(chunks)
        print(f"  ✅ {product_code}: {len(chunks)} chunks")

    print(f"\n🔢 Total chunks: {len(all_chunks)}")
    print("⚙️  Generando embeddings (esto tarda solo la primera vez)...")

    # ✅ Una sola colección con todos los productos
    vectorstore = Chroma.from_documents(
        documents=all_chunks,
        embedding=embeddings,
        persist_directory=VECTORSTORE_PATH
    )

    print(f"✅ Índice creado en {VECTORSTORE_PATH}")
    print(f"✅ Total vectores: {vectorstore._collection.count()}")

if __name__ == "__main__":
    build_index()