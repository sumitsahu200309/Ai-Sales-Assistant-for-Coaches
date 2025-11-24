# email_classifier.py
from ollama_client import ask_ollama

INTENT_PROMPT = """
You are an AI assistant trained to classify coaching business emails.

Classify the email into EXACTLY one of these categories:
- lead
- question
- refund
- partnership
- spam

Rules:
- Answer ONLY with the category name.
- No explanation.
- No extra words.

Email:
\"\"\"{email_text}\"\"\"
"""

def classify_intent(email_text: str) -> str:
    prompt = INTENT_PROMPT.format(email_text=email_text)
    result = ask_ollama(prompt)
    return result.strip().lower()
