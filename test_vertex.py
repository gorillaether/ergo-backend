import vertexai
from vertexai.generative_models import GenerativeModel
import os

project_id = "ergo-plan"
location = "us-west1"

print(f"Initializing Vertex AI for {project_id} in {location}...")
vertexai.init(project=project_id, location=location)

# List of model names to try
models_to_try = ["gemini-1.5-flash-001", "gemini-1.5-flash", "gemini-1.0-pro", "gemini-pro"]

for model_name in models_to_try:
    print(f"\nTesting model: {model_name}")
    try:
        model = GenerativeModel(model_name)
        response = model.generate_content("Hello, can you hear me?")
        print(f"✅ SUCCESS! Model '{model_name}' works.")
        print(f"Response: {response.text}")
        break  # Stop at the first working one
    except Exception as e:
        print(f"❌ FAILED: {model_name}")
        print(f"Error: {e}") # Uncomment for full logs if needed
