from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

EMBED_MODEL = "nomic-embed-text"

embeddings = OllamaEmbeddings(model=EMBED_MODEL)


def learn_from_correction(product_code, question, correct_answer):

    text = f"""
Corrección verificada por administrador.

Pregunta del usuario:
{question}

Respuesta correcta:
{correct_answer}
"""

    doc = Document(
        page_content=text,
        metadata={
            "producto": product_code,
            "tipo_documento": "aprendizaje_admin"
        }
    )

    db = Chroma(
        persist_directory=f"vector_db/{product_code}",
        embedding_function=embeddings
    )

    db.add_documents([doc])
