import json
import requests


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.2:3b"


VALID_CATEGORIES = [
    "Hardware",
    "Software",
    "Network",
    "Access",
    "Security",
    "Other",
]


VALID_PRIORITIES = [
    "High",
    "Medium",
    "Low",
]


def ask_ai(prompt):
    """
    Send a prompt to the local Ollama model
    and return the AI response.
    """

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,
        },
    }

    try:

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=60,
        )

        response.raise_for_status()

        data = response.json()

        return data["response"].strip()

    except requests.exceptions.RequestException as error:

        raise RuntimeError(
            f"AI service error: {error}"
        )

    except (KeyError, ValueError):

        raise RuntimeError(
            "AI service returned an invalid response."
        )


def classify_ticket(ticket_text):
    """
    Classify a support ticket using the local AI model.

    Returns:
        {
            "category": "...",
            "priority": "...",
            "summary": "..."
        }
    """

    prompt = f"""
You are an IT support ticket classification system.

Analyze the following support ticket.

Ticket:
{ticket_text}

Choose exactly ONE category from:

Hardware
Software
Network
Access
Security
Other

Choose exactly ONE priority from:

High
Medium
Low

Priority guidelines:

High:
- Critical business outage
- Security incident
- User completely unable to access an essential system
- Major network outage
- Multiple users affected

Medium:
- Important issue affecting one user
- Application problems
- Performance problems
- Connectivity problems affecting one user

Low:
- General questions
- Minor requests
- Non-urgent issues

Return ONLY valid JSON.

Do not include markdown.
Do not include explanations outside the JSON.

Required format:

{{
    "category": "Network",
    "priority": "Medium",
    "summary": "Short description of the customer's issue."
}}
"""

    try:

        ai_response = ask_ai(prompt)

        # ----------------------------------------------------
        # Remove possible markdown formatting
        # ----------------------------------------------------

        ai_response = (
            ai_response
            .replace("```json", "")
            .replace("```", "")
            .strip()
        )

        # ----------------------------------------------------
        # Parse JSON
        # ----------------------------------------------------

        result = json.loads(ai_response)

        category = str(
            result.get("category", "Other")
        ).strip()

        priority = str(
            result.get("priority", "Low")
        ).strip()

        summary = str(
            result.get("summary", "")
        ).strip()

        # ----------------------------------------------------
        # Validate category
        # ----------------------------------------------------

        category_map = {
            "hardware": "Hardware",
            "software": "Software",
            "network": "Network",
            "access": "Access",
            "security": "Security",
            "other": "Other",
        }

        category = category_map.get(
            category.lower(),
            "Other",
        )

        # ----------------------------------------------------
        # Validate priority
        # ----------------------------------------------------

        priority_map = {
            "high": "High",
            "medium": "Medium",
            "low": "Low",
        }

        priority = priority_map.get(
            priority.lower(),
            "Low",
        )

        # ----------------------------------------------------
        # Fallback summary
        # ----------------------------------------------------

        if not summary:

            summary = (
                "Support ticket submitted by the customer."
            )

        return {
            "category": category,
            "priority": priority,
            "summary": summary,
        }

    except json.JSONDecodeError:

        # ----------------------------------------------------
        # AI returned invalid JSON
        # ----------------------------------------------------

        return {
            "category": "Other",
            "priority": "Low",
            "summary": (
                "The ticket could not be automatically "
                "classified. Manual review is required."
            ),
        }

    except Exception as error:

        return {
            "category": "Other",
            "priority": "Low",
            "summary": (
                f"AI classification unavailable. "
                f"Manual review required."
            )
        }