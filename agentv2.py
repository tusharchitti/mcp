import requests
import json
import re

OLLAMA_URL = "http://localhost:11434/api/generate"
HOTEL_API_BASE = "http://localhost:8080"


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
        print("❌ LLM error:", e)
        return ""


# =========================
# 🔹 OPENAPI FETCH
# =========================
def get_openapi_spec():
    try:
        res = requests.get(f"{HOTEL_API_BASE}/openapi")
        return res.json()
    except Exception as e:
        print("❌ Failed to fetch OpenAPI:", e)
        return {}


# =========================
# 🔹 GENERIC API CALL
# =========================
def call_api(endpoint, params):
    try:
        res = requests.get(f"{HOTEL_API_BASE}{endpoint}", params=params)
        return res.json()
    except Exception as e:
        print(f"❌ API error ({endpoint}):", e)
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

Here is the API specification:
{json.dumps(openapi_spec)}

User query: {user_query}

Decide which APIs to call and parameters.

Respond ONLY in JSON:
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

    # 🔹 Call LLM
    llm_output = call_llm(prompt)

    print("\n🧠 LLM OUTPUT:\n", llm_output)

    # 🔹 Extract JSON safely
    match = re.search(r"\{.*\}", llm_output, re.DOTALL)

    if not match:
        print("❌ No valid JSON from LLM")
        return

    try:
        actions_json = json.loads(match.group())
    except Exception as e:
        print("❌ JSON parse error:", e)
        return

    # 🔹 Execute APIs
    results = {}

    for action in actions_json.get("actions", []):
        endpoint = action.get("endpoint")
        params = action.get("params", {})

        if endpoint:
            results[endpoint] = call_api(endpoint, params)

    # 🔹 Merge logic
    hotels = results.get("/search", [])
    discounts = results.get("/discounts", [])

    final_results = merge_results(hotels, discounts)

    print("\n🔥 FINAL RESULT:\n")
    print(json.dumps(final_results, indent=2))


# =========================
# 🔹 RUN
# =========================
if __name__ == "__main__":
    query = input("Enter your query: ")
    run_agent(query)