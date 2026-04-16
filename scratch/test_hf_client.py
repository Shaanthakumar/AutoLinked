from huggingface_hub import InferenceClient
import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("TOKEN")
model = "mistralai/Mistral-7B-Instruct-v0.3"

print(f"Testing with InferenceClient and model: {model}")
client = InferenceClient(model=model, token=token)

try:
    response = client.text_generation("Hi, who are you?", max_new_tokens=20)
    print(f"Response: {response}")
except Exception as e:
    print(f"Error: {e}")
