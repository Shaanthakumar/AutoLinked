from huggingface_hub import InferenceClient
import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("TOKEN")
model = "mistralai/Mistral-7B-Instruct-v0.3"

client = InferenceClient(model=model, token=token)

try:
    response = client.chat_completion(
        messages=[{"role": "user", "content": "Hi, who are you?"}],
        max_tokens=20
    )
    print(f"Response: {response.choices[0].message.content}")
except Exception as e:
    print(f"Error: {e}")
