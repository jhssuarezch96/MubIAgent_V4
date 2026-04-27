import os
import re
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_ollama import OllamaLLM, OllamaEmbeddings

MODEL_NAME       = "llama3.2:3b"
EMBED_MODEL      = "nomic-embed-text"
BASE_DIR         = os.path.dirname(os.path.abspath(__file__))
VECTORSTORE_PATH = os.path.join(BASE_DIR, "..", "data", "vectorstore")

embeddings = OllamaEmbeddings(model=EMBED_MODEL)

llm = OllamaLLM(
    model=MODEL_NAME,
    temperature=0,
    num_predict=200,      # respuestas más cortas y concretas
    repeat_penalty=1.1,   # 1.3 era muy alto, cortaba frases útiles
    num_ctx=1024,
    top_k=10,
    top_p=0.9,
)


@lru_cache(maxsize=1)
def get_vectorstore():
    if not os.path.exists(VECTORSTORE_PATH):
        raise FileNotFoundError(
            "Índice no encontrado. Corre: python scripts/build_index.py"
        )
    return Chroma(
        persist_directory=VECTORSTORE_PATH,
        embedding_function=embeddings
    )


def detect_product(question: str) -> str | None:
    pattern = r"\b\d{2}[A-Z]{2}\d{2}\b"
    match   = re.search(pattern, question.upper())
    return match.group(0) if match else None


def check_vectorstore() -> bool:
    """Verifica que el índice existe. Retorna True si está listo."""
    if not os.path.exists(VECTORSTORE_PATH):
        print("⚠️  Índice no encontrado. Corre: python scripts/build_index.py")
        return False
    try:
        db    = get_vectorstore()
        count = db._collection.count()
        print(f"✅ Vectorstore listo — {count} chunks indexados")
        return True
    except Exception as e:
        print(f"❌ Error cargando vectorstore: {e}")
        return False


def ask_agent_stream(question: str, product_memory: str = None):

    detected_product = detect_product(question)
    product_code     = detected_product or product_memory

    if not product_code:
        # Búsqueda general sin filtrar por código
        results  = db.similarity_search_with_score(question, k=4)
        relevant = [doc for doc, score in results if score < 1.2]
        if not relevant:
            yield "No encontré información relacionada. Intenta incluir el código del producto."
            return
        context = "\n\n".join([doc.page_content for doc in relevant])
        product_code = "N/A"

    try:
        db = get_vectorstore()
    except FileNotFoundError as e:
        yield str(e)
        return

    # Búsqueda sin filtro rígido — el product_code va en la query
    query_with_code = f"{product_code} {question}"
    results = db.similarity_search_with_score(query_with_code, k=6)

    # Filtrar por score Y por presencia del código en el contenido
    relevant = [
        doc for doc, score in results
        if score < 1.4 and product_code.upper() in doc.page_content.upper()
    ]

    # Si el filtro por código es muy estricto, usar los mejores resultados igual
    if not relevant:
        relevant = [doc for doc, score in results[:3] if score < 1.0]

    if not relevant:
        yield f"No encontré información sobre eso en la ficha técnica de {product_code}."
        return

    context = "\n\n".join([doc.page_content for doc in relevant])

    # Si el contexto es muy corto o genérico, no llamar al LLM
    context_text = "\n\n".join([doc.page_content for doc in relevant])
    
    # Verificar que el contexto realmente habla del producto
    if context_text.count(product_code.upper()) == 0:
        yield f"No encontré información específica sobre {product_code} en los documentos. Verifica que el código sea correcto."
        return

    # Detectar si la pregunta es sobre un tema no cubierto
    keywords_question = set(question.lower().split())
    context_words     = set(context_text.lower().split())
    overlap           = keywords_question & context_words
    
    if len(overlap) < 2:
        yield f"Los documentos de {product_code} no contienen información sobre ese tema específico."
        return

    context = context_text

    system = f"""Eres MubIAgent. Responde ÚNICAMENTE con información del CONTEXTO proporcionado.

PROHIBIDO ABSOLUTO:
- Inventar, inferir o deducir información que no esté en el CONTEXTO.
- Usar conocimiento propio sobre el producto.
- Si el CONTEXTO no menciona el tema preguntado, responde EXACTAMENTE:
  "El documento de {product_code} no especifica esa información."

INSTRUCCIONES:
- Cita solo lo que está textualmente en el CONTEXTO.
- Si hay datos concretos (medidas, materiales, posiciones), listarlos tal como aparecen.
- Máximo 3 párrafos. Sin introducciones."""

    prompt = f"""{system}

PRODUCTO CONSULTADO: {product_code}

CONTEXTO DE DOCUMENTOS:
{context}

PREGUNTA: {question}

RESPUESTA:"""

    for chunk in llm.stream(prompt):
        yield chunk