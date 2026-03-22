import json
import os

def load_knowledge_base(data_dir: str = "knowledge_base") -> str:
    """Load all bank JSON files and return as a single context string."""
    context_parts = []

    for filename in os.listdir(data_dir):
        if not filename.endswith(".json"):
            continue

        filepath = os.path.join(data_dir, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        bank_name = data.get("bank", filename)
        context_parts.append(f"=== {bank_name} ===")

        topics = data.get("topics", {})
        for topic, info in topics.items():
            content = info.get("content", "").strip()
            if content:
                context_parts.append(f"--- {topic.upper()} ---")
                context_parts.append(content)

    return "\n\n".join(context_parts)


if __name__ == "__main__":
    context = load_knowledge_base()
    print(f"Total context length: {len(context)} characters")
    print(context[:500])  # preview first 500 chars