import json
import os
from datetime import datetime


def save_feedback(product_code, question, answer, rating):

    os.makedirs("feedback", exist_ok=True)

    feedback_file = f"feedback/{product_code}.json"

    entry = {
        "question": question,
        "answer": answer,
        "rating": rating,
        "timestamp": datetime.now().isoformat()
    }

    if os.path.exists(feedback_file):
        with open(feedback_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = []

    data.append(entry)

    with open(feedback_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)