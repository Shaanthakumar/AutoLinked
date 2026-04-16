from huggingface_hub import InferenceClient
import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("TOKEN")
model = "microsoft/Phi-3-mini-4k-instruct"

client = InferenceClient(token=token) # Let it use default model if needed, or specify

try:
    print(f"Testing {model} with client.text_generation...")
    response = client.text_generation("Hi, who are you?", model=model, max_new_tokens=20)
    print(f"Response: {response}")
except Exception as e:
    print(f"Error: {e}")
