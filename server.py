import os
import requests
from flask import Flask, request, render_template
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

# Configure OpenAI client for Ollama
api_key = os.getenv("OPENAI_API_KEY", "ollama")
base_url = os.getenv("LLM_ENDPOINT", "http://localhost:11434/v1")
model = os.getenv("LLM_MODEL", "llama3.2:latest")

print(f"Connecting to: {base_url}")
print(f"Using model: {model}")

client = OpenAI(api_key=api_key, base_url=base_url)

def test_ollama_connection():
    """Test if Ollama is accessible"""
    try:
        response = requests.get(f"{base_url.replace('/v1', '')}/api/tags", timeout=5)
        if response.status_code == 200:
            print("✅ Ollama server is accessible")
            return True
    except requests.exceptions.RequestException as e:
        print(f"❌ Cannot connect to Ollama: {e}")
    return False

@app.route("/", methods=["GET", "POST"])
def index():
    response = ""
    if request.method == "POST":
        input_prompt = request.form.get("prompt", "").strip()
        if not input_prompt:
            response = "Error: Please enter a prompt"
        else:
            try:
                print(f"Sending request to model: {model}")
                resp = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": input_prompt},
                    ],
                    max_tokens=500,
                    temperature=0.7
                )
                response = resp.choices[0].message.content
                print("✅ Successfully generated response")
            except Exception as e:
                app.logger.exception("LLM call failed")
                error_msg = str(e)
                if "Connection" in error_msg or "connect" in error_msg.lower():
                    response = f"Error: Cannot connect to Ollama server at {base_url}\n\nTroubleshooting:\n1. Make sure Ollama is running: 'ollama serve'\n2. Verify endpoint: {base_url}\n3. Check if model '{model}' exists: 'ollama list'"
                else:
                    response = f"Error: {error_msg}"
    
    return render_template('index.html', 
                         response=response, 
                         endpoint=base_url, 
                         model_name=model)

@app.route("/health")
def health():
    """Health check endpoint"""
    ollama_status = test_ollama_connection()
    return {
        "status": "healthy" if ollama_status else "unhealthy",
        "ollama_connected": ollama_status,
        "endpoint": base_url,
        "model": model
    }

if __name__ == "__main__":
    print("🚀 Starting AI Generator with Ollama...")
    print(f"📡 Endpoint: {base_url}")
    print(f"🤖 Model: {model}")
    
    if test_ollama_connection():
        print("✅ Ollama connection successful!")
    else:
        print("⚠️  Warning: Cannot connect to Ollama. Please check your setup.")
    
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)