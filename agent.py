import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"
HOTEL_API_BASE = "http://localhost:8080"


# =========================
# 🔹 LLM CALL
# =========================
def call_llm(prompt):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "mistral",
            "prompt": prompt,
            "stream": False
        }
    )
    return response.json()["response"]


# =========================
# 🔹 TOOLS
# =========================
def search_hotels(city=None, max_price=None):
    params = {}
    if city:
        params["city"] = city
    if max_price:
        params["maxPrice"] = max_price

    res = requests.get(f"{HOTEL_API_BASE}/search", params=params)
    return res.json()


def get_discounts(city=None):
    params = {}
    if city:
        params["city"] = city

    res = requests.get(f"{HOTEL_API_BASE}/discounts", params=params)
    return res.json()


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
# 🔹 AGENT (CORE LOGIC)
# =========================
def run_agent(user_query):
    prompt = f"""
You are a travel assistant.

Available tools:
1. search_hotels → use for finding hotels
2. get_discounts → use for deals/offers

Rules:
- If user asks for cheap/budget → use search_hotels
- If user asks for deals/offers → ALSO use get_discounts
- Extract city and maxPrice if present

Respond ONLY in JSON:
{{
  "actions": [
    {{
      "tool": "search_hotels",
      "params": {{
        "city": "...",
        "maxPrice": number
      }}
    }},
    {{
      "tool": "get_discounts",
      "params": {{
        "city": "..."
      }}
    }}
  ]
}}

User: {user_query}
"""

    # 🔹 Call LLM
    llm_output = call_llm(prompt)

    # Clean output (important)
    llm_output = llm_output.strip().replace("```json", "").replace("```", "")

    print("\n🧠 LLM OUTPUT:\n", llm_output)

    try:
        actions_json = json.loads(llm_output)
    except:
        print("❌ Failed to parse LLM output")
        return

    hotels = []
    discounts = []

    # 🔹 Execute tools
    for action in actions_json.get("actions", []):
        tool = action.get("tool")
        params = action.get("params", {})

        if tool == "search_hotels":
            hotels = search_hotels(
                city=params.get("city"),
                max_price=params.get("maxPrice")
            )

        elif tool == "get_discounts":
            discounts = get_discounts(
                city=params.get("city")
            )

    # 🔹 Merge
    final_results = merge_results(hotels, discounts)

    print("\n🔥 FINAL RESULT:\n")
    print(json.dumps(final_results, indent=2))


# =========================
# 🔹 RUN
# =========================
if __name__ == "__main__":
    query = input("Enter your query: ")
    run_agent(query)