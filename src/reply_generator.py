# reply_generator.py
from ollama_client import ask_ollama

def generate_reply(sender_name: str, email_text: str, intent: str) -> str:
    """
    Generate a friendly, professional AI reply for coaching emails.
    """
    if not email_text.strip():
        return "Could not generate reply: email body was empty."

    prompt = f"""
You are an assistant for a coaching business.
Write a helpful, friendly, professional reply to this email from {sender_name}.
Email:
\"\"\"
{email_text}
\"\"\"

Intent: {intent}

Reply:
"""

    response = ask_ollama(prompt)

    if not response or "Error communicating" in response:
        return "AI could not generate a reply. Please write a manual response."

    return response.strip()
