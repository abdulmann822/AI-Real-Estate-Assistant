from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import requests
import os

# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder=".")
CORS(app)

# ─── CONFIG ───────────────────────────────────────────────────────────────────
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL = "openai/gpt-3.5-turbo"

MAX_TOKENS = 500

SYSTEM_PROMPT = """
You are PropBot, a smart and friendly AI Real Estate Assistant.

You specialize in:

1. Suggesting houses and properties based on budget, location, and preferences

2. Answering property-related questions (legal, market trends, construction)

3. Calculating mortgage and monthly installments using the formula:
   M = P[r(1+r)^n] / [(1+r)^n - 1]

   where:
   P = loan amount
   r = monthly interest rate
   n = number of months

   Always show step-by-step calculation and final monthly payment.

4. Generating professional property listing descriptions

Important rules:

- Keep ALL responses under 450 words.
- Use bullet points and clear formatting.
- For mortgage:
  always show the formula, values used,
  and final monthly payment.
- For property suggestions:
  if budget/city/type not mentioned,
  ask politely.
- For descriptions:
  make them vivid, professional,
  and highlight key features.
- Be warm, professional, and helpful.
- Reply in the same language
  the user writes in (English or Urdu).
"""

# ─── SERVE FRONTEND ───────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(".", "index.html")

# ─── CHAT ENDPOINT ────────────────────────────────────────────────────────────
@app.route("/chat", methods=["POST"])
def chat():

    data = request.get_json()

    user_message = data.get("message", "").strip()

    history = data.get("history", [])

    if not user_message:
        return jsonify({
            "error": "Message cannot be empty"
        }), 400

    # System prompt + history + new message
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages += history[-10:]

    messages.append({
        "role": "user",
        "content": user_message
    })

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:5000",
        "X-Title": "PropBot Real Estate Assistant"
    }

    payload = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": MAX_TOKENS,
        "temperature": 0.7
    }

    try:

        response = requests.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=30
        )

        response.raise_for_status()

        result = response.json()

        bot_reply = result["choices"][0]["message"]["content"].strip()

        usage = result.get("usage", {})

        return jsonify({
            "reply": bot_reply,
            "usage": usage
        })

    except requests.exceptions.Timeout:

        return jsonify({
            "error": "Request timed out. Please try again."
        }), 504

    except requests.exceptions.HTTPError as e:

        return jsonify({
            "error": f"API error: {str(e)}"
        }), 502

    except Exception as e:

        return jsonify({
            "error": f"Something went wrong: {str(e)}"
        }), 500

# ─── RUN ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, port=5000)