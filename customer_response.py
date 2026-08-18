from ai_service import ask_ai


def generate_customer_response(
    subject,
    description,
    category,
    priority,
    knowledge_solution,
    ai_guidance,
):
    """
    Generate a professional customer-facing response
    using the local Ollama model.
    """

    prompt = f"""
You are an experienced IT support agent.

Generate a professional, concise and helpful
customer-facing response for the following support ticket.

Ticket Subject:
{subject}

Customer Issue:
{description}

Category:
{category}

Priority:
{priority}

Knowledge Base Recommended Solution:
{knowledge_solution}

AI Resolution Guidance:
{ai_guidance}

Requirements:

1. Address the customer professionally.
2. Acknowledge their issue.
3. Clearly explain the recommended troubleshooting steps.
4. Do not invent technical information.
5. Only use information supported by the knowledge base
   and AI resolution guidance.
6. Do not mention artificial intelligence, Ollama,
   AI classification, keyword matching, or internal systems.
7. Do not mention internal agent notes.
8. Keep the response concise and easy to understand.
9. If escalation is recommended, clearly tell the customer
   that the issue will be escalated to the appropriate
   support team.
10. End with:

Regards,
IT Support Team

Return only the customer-facing response.
"""

    response = ask_ai(prompt)

    return response