from huggingface_hub import InferenceClient
import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("TOKEN")
model = "HuggingFaceH4/zephyr-7b-beta"

client = InferenceClient(model=model, token=token)

try:
    response = client.text_generation("Hi, who are you?", max_new_tokens=20)
    print(f"Response: {response}")
except Exception as e:
    print(f"Error: {e}")
