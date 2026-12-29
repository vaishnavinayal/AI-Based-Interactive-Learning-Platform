import os
from dotenv import load_dotenv
from google import genai
import traceback

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents='say hello world'
    )
    print("Success:", response.text)
except Exception as e:
    print("Error during execution:")
    traceback.print_exc()
