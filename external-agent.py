import requests
import json

HOTEL_API_BASE = "http://localhost:8080"


def fetch_spec():
    print("📄 Fetching OpenAPI spec...")
    res = requests.get(f"{HOTEL_API_BASE}/openapi.json")
    print(f"Status: {res.status_code}")
    print(f"Raw response: '{res.text}'")  # add this


def list_operations(spec):
    print("\n🔍 Discovered operations:")
    operations = {}
    for path, methods in spec["paths"].items():
        for method, details in methods.items():
            op_id = details.get("operationId", "unknown")
            summary = details.get("summary", "")
            params = [p["name"] for p in details.get("parameters", [])]
            print(f"  [{method.upper()}] {path}  →  {op_id}  |  params: {params}")
            operations[op_id] = {
                "path": path,
                "method": method,
                "params": details.get("parameters", [])
            }
    return operations


def call_operation(operations, op_id, inputs={}):
    op = operations.get(op_id)
    if not op:
        print(f"❌ Operation '{op_id}' not found in spec")
        return

    path = op["path"]
    method = op["method"]

    query_params = {}
    for p in op["params"]:
        if p["name"] in inputs:
            if p["in"] == "query":
                query_params[p["name"]] = inputs[p["name"]]
            elif p["in"] == "path":
                path = path.replace(f"{{{p['name']}}}", str(inputs[p["name"]]))

    url = f"{HOTEL_API_BASE}{path}"
    print(f"\n🚀 Calling [{method.upper()}] {url}  params={query_params}")

    res = requests.request(method.upper(), url, params=query_params)
    return res.json()


if __name__ == "__main__":
    spec = fetch_spec()
    operations = list_operations(spec)

    print("\n" + "="*50)
    print("🏨 Test 1: searchHotels (city=Delhi, sortBy=price)")
    result = call_operation(operations, "searchHotels", {
        "city": "Delhi",
        "sortBy": "price"
    })
    print(json.dumps(result, indent=2))

    print("\n" + "="*50)
    print("💸 Test 2: searchWithDiscounts (city=Delhi, maxPrice=13000)")
    result = call_operation(operations, "searchWithDiscounts", {
        "city": "Delhi",
        "maxPrice": 13000
    })
    print(json.dumps(result, indent=2))

    print("\n" + "="*50)
    print("🏨 Test 3: getHotelById (id=2)")
    result = call_operation(operations, "getHotelById", {"id": "2"})
    print(json.dumps(result, indent=2))

    print("\n" + "="*50)
    print("🎟️  Test 4: getDiscounts (city=Delhi)")
    result = call_operation(operations, "getDiscounts", {"city": "Delhi"})
    print(json.dumps(result, indent=2))