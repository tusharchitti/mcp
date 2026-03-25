from fastapi import FastAPI
from pydantic import BaseModel
import requests
import json
import re

app = FastAPI()

OLLAMA_URL = "http://localhost:11434/api/generate"
HOTEL_API_BASE = "http://localhost:8080"


# =========================
# 🔹 REQUEST MODEL
# =========================
class MCPRequest(BaseModel):
    query: str


# =========================
# 🔹 LLM CALL
# =========================
def call_llm(prompt):
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": "mistral",
                "prompt": prompt,
                "stream": False
            }
        )
        return response.json()["response"]
    except Exception as e:
        return f"LLM error: {e}"


# =========================
# 🔹 OPENAPI FETCH
# =========================
def get_openapi_spec():
    try:
        res = requests.get(f"{HOTEL_API_BASE}/openapi")
        return res.json()
    except:
        return {}


# =========================
# 🔹 GENERIC API CALL
# =========================
def call_api(endpoint, params):
    try:
        res = requests.get(f"{HOTEL_API_BASE}{endpoint}", params=params)
        return res.json()
    except:
        return []


# =========================
# 🔹 MERGE LOGIC
# =========================
def merge_results(hotels, discounts):
    final_results = []

    for hotel in hotels:
        discount = next(
            (d for d in discounts if d["hotelId"] == hotel["id"]),
            None
        )

        if discount:
            final_price = hotel["price"] * (1 - discount["discountPercent"] / 100)
        else:
            final_price = hotel["price"]

        final_results.append({
            "name": hotel["name"],
            "city": hotel["city"],
            "price": hotel["price"],
            "discountPercent": discount["discountPercent"] if discount else None,
            "finalPrice": round(final_price, 2)
        })

    return final_results


# =========================
# 🔹 AGENT
# =========================
def run_agent(user_query):

    openapi_spec = get_openapi_spec()

    prompt = f"""
You are an AI agent.

STRICT RULES:
- Output ONLY valid JSON
- No explanation
- No markdown

API spec:
{json.dumps(openapi_spec)}

User query: {user_query}

Respond:
{{
  "actions": [
    {{
      "endpoint": "/search",
      "params": {{
        "city": "...",
        "maxPrice": number
      }}
    }},
    {{
      "endpoint": "/discounts",
      "params": {{
        "city": "..."
      }}
    }}
  ]
}}
"""

    llm_output = call_llm(prompt)

    # Extract JSON safely
    match = re.search(r"\{.*\}", llm_output, re.DOTALL)
    if not match:
        return {"error": "No valid JSON from LLM", "raw": llm_output}

    try:
        actions_json = json.loads(match.group())
    except Exception as e:
        return {"error": "JSON parse failed", "raw": llm_output}

    results = {}

    for action in actions_json.get("actions", []):
        endpoint = action.get("endpoint")
        params = action.get("params", {})

        if endpoint:
            results[endpoint] = call_api(endpoint, params)

    hotels = results.get("/search", [])
    discounts = results.get("/discounts", [])

    final_results = merge_results(hotels, discounts)

    return final_results


# =========================
# 🔹 MCP ENDPOINT
# =========================
@app.post("/mcp")
def mcp_handler(req: MCPRequest):
    result = run_agent(req.query)
    return {
        "query": req.query,
        "results": result
    }