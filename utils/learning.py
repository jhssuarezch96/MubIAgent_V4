import json
import os

KNOWLEDGE_FILE = "data/knowledge.json"

def learn_from_correction(product_code: str, question: str, answer: str):
    os.makedirs("data", exist_ok=True)
    data = {}
    if os.path.exists(KNOWLEDGE_FILE):
        with open(KNOWLEDGE_FILE) as f:
            data = json.load(f)
    data[product_code] = {"question": question, "answer": answer}
    with open(KNOWLEDGE_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)