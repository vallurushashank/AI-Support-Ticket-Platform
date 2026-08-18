import requests


OLLAMA_URL = "http://localhost:11434/api/generate"


payload = {
    "model": "llama3.2:3b",
    "prompt": "Explain what an IT support ticket is in one sentence.",
    "stream": False,
}


response = requests.post(
    OLLAMA_URL,
    json=payload,
    timeout=60,
)


response.raise_for_status()


data = response.json()


print("\nAI Response:")
print(data["response"])