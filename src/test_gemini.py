from dotenv import load_dotenv
import os
from google import genai

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

resp = client.models.generate_content(
    model="gemini-3.5-flash-lite",   # if you get a 404, check the current model name in the Gemini docs
    contents="Say hello in one sentence."
)
print(resp.text)