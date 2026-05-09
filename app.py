from flask import Flask, render_template, request, jsonify
from google import genai
from google.genai import errors
import os
from dotenv import load_dotenv

load_dotenv()
# Initializing the latest 2026 SDK client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

app = Flask(__name__)


def caesar_cipher(text, shift):
    result = ""
    for char in text:
        if char.isalpha():
            start = ord('A') if char.isupper() else ord('a')
            result += chr((ord(char) - start + shift) % 26 + start)
        else:
            result += char
    return result


def vigenere_cipher(text, key):
    result = ""
    key = key.lower()
    key_index = 0
    for char in text:
        if char.isalpha():
            start = ord('A') if char.isupper() else ord('a')
            shift = ord(key[key_index % len(key)]) - ord('a')  # Key cycling
            result += chr((ord(char) - start + shift) % 26 + start)
            key_index += 1
        else:
            result += char
    return result


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/encrypt', methods=['POST'])
def handle_encryption():
    try:
        data = request.json
        msg, method, key_in = data.get("message", ""), data.get("method", "caesar"), data.get("key", "")

        if not msg: return jsonify({"error": "No message"})

        # Logic for choosing cipher type
        if method == "vigenere":
            encrypted = vigenere_cipher(msg, str(key_in) if key_in else "key")
            desc = "Vigenère (polyalphabetic)"
        else:
            shift = int(key_in) if str(key_in).isdigit() else 3
            encrypted = caesar_cipher(msg, shift)
            desc = "Caesar (fixed shift)"

        # Strict prompt for concise analysis
        prompt = (
            f"Ciphertext: '{encrypted}'. Type: {desc}. "
            "Break it. Provide ONLY: 1. Key, 2. Plaintext, 3. Brief Logic."
        )

        try:
            # Using the latest 2026 ultra-fast model
            response = client.models.generate_content(
                model="gemini-3.1-flash-lite",
                contents=prompt,
                config={'max_output_tokens': 100}  # Limits rambling
            )
            ai_out = response.text
        except errors.ClientError:
            ai_out = "⚠️ AI Busy. Try again in 30s."

        return jsonify({"encrypted": encrypted, "ai_analysis": ai_out})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)