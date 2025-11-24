# lead_scoring.py
from ollama_client import ask_ollama

def score_lead(email_text: str) -> int:
    """
    Assign a lead score (0-100) for an email.
    Only meaningful if intent is 'lead'.
    """
    prompt = f"""
You are an AI scoring leads for a coaching business.
Score the likelihood that this email is a hot lead from 0 to 100 (0 = not a lead, 100 = very hot lead):

Email: \"\"\"{email_text}\"\"\"
Respond only with the number.
"""
    result = ask_ollama(prompt)
    try:
        score = int(result.strip())
    except:
        score = 0
    # clamp to 0-100
    return max(0, min(100, score))
