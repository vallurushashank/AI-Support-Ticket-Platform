from ai_service import ask_ai


prompt = """
A user cannot connect to the company Wi-Fi.

Classify this support issue in one word:
Hardware, Software, Network, Access, or Other.
"""


response = ask_ai(prompt)


print("\nAI Classification:")
print(response)