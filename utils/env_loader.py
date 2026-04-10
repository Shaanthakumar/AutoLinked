from dotenv import load_dotenv
import os

load_dotenv()

def get_env(key, default=None, required=False):
    value = os.getenv(key, default)
    if required and not value:
        raise ValueError(f"Missing env variable: {key}")
    return value