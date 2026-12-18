import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
STORE_NAME = os.getenv("FILE_SEARCH_STORE_NAME", "").strip()

SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
Tone: helpful, factual, concise.
Only answer using the uploaded docs.
Max 5 bullet points; else link to the doc.
Cite up to 3 "Article URL:" lines per reply."""

QUESTION = "How do I add a YouTube video?"


def test_optibot():
    if not API_KEY:
        raise ValueError("Thiếu GEMINI_API_KEY trong file .env")
    if not STORE_NAME:
        raise ValueError("Thiếu FILE_SEARCH_STORE_NAME trong file .env (hãy copy từ log của uploader.py)")

    client = genai.Client(api_key=API_KEY)

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=QUESTION,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[
                types.Tool(
                    file_search=types.FileSearch(
                        file_search_store_names=[STORE_NAME]
                    )
                )
            ],
            temperature=0.2,
        ),
    )

    print("=" * 50)
    print(f"QUESTION: {QUESTION}")
    print("=" * 50)
    print(response.text)
    print("=" * 50)


if __name__ == "__main__":
    test_optibot()