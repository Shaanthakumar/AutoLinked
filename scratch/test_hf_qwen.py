import requests
import os
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("TOKEN")
model = "Qwen/Qwen2.5-7B-Instruct"

print(f"Testing model: {model}")
url = f"https://api-inference.huggingface.co/models/{model}"
headers = {"Authorization": f"Bearer {token}"}
payload = {"inputs": "Hi, who are you?"}

try:
    response = requests.post(url, headers=headers, json=payload, timeout=20)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
