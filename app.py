from flask import Flask, render_template, request, jsonify
from google import genai
from google.genai import errors
import os
from dotenv import load_dotenv

# 1. Setup environment and Client
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

app = Flask(__name__)

def caesar_cipher(text, shift):
    """Encodes text by shifting characters."""
    result = ""
    for char in text:
        if char.isalpha():
            start = ord('A') if char.isupper() else ord('a')
            result += chr((ord(char) - start + shift) % 26 + start)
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
        message = data.get("message", "")
        # Ensure shift is a valid integer
        try:
            shift = int(data.get("shift", 3))
        except (ValueError, TypeError):
            shift = 3

        if not message:
            return jsonify({"encrypted": "", "ai_analysis": "Please enter text."})

        # Step 1: Encrypt locally
        encrypted_text = caesar_cipher(message, shift)

        # Step 2: Prepare AI Prompt
        prompt = (
            f"Ciphertext: '{encrypted_text}'. This is a Caesar cipher. "
            "Identify the shift key, decrypt it, and explain your logic."
        )

        # Step 3: Call Gemini with Fallback Logic
        try:
            # Primary: Try the 2026 stable model
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            ai_analysis = response.text
        except errors.ClientError as e:
            if "404" in str(e):
                # Fallback: Try the 2.0 model if 2.5 isn't available in your region yet
                try:
                    response = client.models.generate_content(
                        model="gemini-2.0-flash",
                        contents=prompt
                    )
                    ai_analysis = response.text
                except Exception as inner_e:
                    ai_analysis = f"Model error: {str(inner_e)}"
            elif "429" in str(e):
                ai_analysis = "⚠️ Quota exceeded. Please wait 30 seconds."
            else:
                ai_analysis = f"⚠️ API Error: {str(e)}"

        return jsonify({
            "encrypted": encrypted_text,
            "ai_analysis": ai_analysis
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)