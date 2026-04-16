from huggingface_hub import InferenceClient
import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("TOKEN")
model = "HuggingFaceH4/zephyr-7b-beta"

client = InferenceClient(model=model, token=token)

try:
    response = client.chat_completion(
        messages=[{"role": "user", "content": "Hi, who are you?"}],
        max_tokens=20
    )
    print(f"Response: {response.choices[0].message.content}")
except Exception as e:
    print(f"Error: {e}")
