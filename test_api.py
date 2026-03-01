import os
from dotenv import load_dotenv
from openai import OpenAI

# הגדרות נטפרי
os.environ['CURL_CA_BUNDLE'] = ''
os.environ['PYTHONHTTPSVERIFY'] = '0'

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url="https://openai-api.netfree.link/v1"
)

try:
    print("בודק חיבור ל-OpenAI דרך נטפרי...")
    res = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": "say hi"}]
    )
    print("הצלחה! המודל ענה:", res.choices[0].message.content)
except Exception as e:
    print("נכשלנו. השגיאה המפורטת:")
    print(e)