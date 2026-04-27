import json
import os
from datetime import datetime

FEEDBACK_FILE = "data/feedback.json"

def save_feedback(question: str, answer: str, rating: int):
    os.makedirs("data", exist_ok=True)
    entry = {
        "timestamp": datetime.now().isoformat(),
        "question":  question,
        "answer":    answer,
        "rating":    rating
    }
    data = []
    if os.path.exists(FEEDBACK_FILE):
        with open(FEEDBACK_FILE) as f:
            data = json.load(f)
    data.append(entry)
    with open(FEEDBACK_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)