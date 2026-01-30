import os
import json
import uuid
from flask import Flask, request, jsonify
from flask_cors import CORS
from google.cloud import documentai
from google.cloud import firestore
import google.generativeai as genai

app = Flask(__name__)
CORS(app)

# --- Configuration ---
PROJECT_ID = os.environ.get("GCP_PROJECT_ID", "ergo-plan")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# --- Initialize Services ---
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "healthy"}), 200

@app.route('/api/generate-plan', methods=['POST'])
def generate_plan():
    try:
        data = request.json
        financial_state = data.get("financialState", {})
        simulation_results = data.get("simulationResults", {})
        
        # CRITICAL: Grab allocations from input to send back later
        # This prevents the "Cannot convert undefined to object" crash
        current_allocations = financial_state.get("allocations", {
            "Stocks": 0.6, "Bonds": 0.4
        })

        # 1. Check Key
        if not GEMINI_API_KEY:
            return jsonify({
                "plan": {
                    "narrative": "AI Key missing. Please check backend config.",
                    "recommendations": [],
                    "allocations": current_allocations,
                    "riskFlags": []
                }
            }), 200

        # 2. Model
        model = genai.GenerativeModel('gemini-2.0-flash')

        # 3. Prompt (Strictly matched to Plan.tsx interface)
        prompt = f"""You are an ergodicity-aware financial planner.
        
        User Data:
        - Net Worth: ${financial_state.get('netWorth', 0):,.2f}
        - Cash Flow: ${financial_state.get('monthlyCashFlow', 0):,.2f}/mo
        - Ruin Probability: {simulation_results.get('ruinProbability', 0)*100:.2f}%
        - Volatility Drag: {simulation_results.get('volatilityDrag', 0)*100:.2f}%
        - Max Drawdown: {simulation_results.get('maxDrawdown', 0)*100:.1f}%
        
        Generate a JSON response that matches the exact schema below.
        
        REQUIRED JSON STRUCTURE:
        {{
            "narrative": "A 2-3 sentence summary of the financial outlook focusing on ergodicity.",
            "recommendations": [
                {{
                    "id": "1",
                    "priority": "HIGH", 
                    "title": "Actionable Title",
                    "description": "Why this matters...",
                    "action": "Specific step to take immediately",
                    "impact": "Reduces ruin probability by X%"
                }},
                {{
                    "id": "2",
                    "priority": "MEDIUM", 
                    "title": "Secondary Title",
                    "description": "Advice...",
                    "action": "Step to take",
                    "impact": "Improves compounding"
                }}
            ],
            "riskFlags": [
                {{
                    "severity": "CRITICAL", 
                    "message": "High Ruin Probability Alert",
                    "currentValue": {simulation_results.get('ruinProbability', 0)},
                    "targetValue": 0.05
                }}
            ]
        }}
        """

        # 4. Generate & Parse
        response = model.generate_content(prompt)
        cleaned_text = response.text.replace('```json', '').replace('```', '').strip()
        
        try:
            parsed = json.loads(cleaned_text)
        except:
            # Fallback if AI output is messy
            parsed = {}

        # 5. Construct Final Safe Response
        # We merge AI results with the existing allocations to ensure Frontend works
        final_plan = {
            "narrative": parsed.get("narrative", "Analysis generated."),
            "recommendations": parsed.get("recommendations", []),
            "riskFlags": parsed.get("riskFlags", []),
            "allocations": current_allocations # <--- THIS FIXES THE CRASH
        }
        
        return jsonify({"success": True, "plan": final_plan}), 200

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
