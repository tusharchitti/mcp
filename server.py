from mcp.server.fastmcp import FastMCP
import requests

mcp = FastMCP("hotel-search")

@mcp.tool()
def searchHotels(city: str = None, maxPrice: float = None):
    params = {}
    if city:
        params["city"] = city
    if maxPrice:
        params["maxPrice"] = maxPrice

    res = requests.get("http://localhost:8080/search", params=params)
    return res.json()


@mcp.tool()
def getHotelDetails(id: str):
    res = requests.get(f"http://localhost:8080/hotel/{id}")
    if res.status_code != 200:
        return "Hotel not found"
    return res.json()


if __name__ == "__main__":
    #mcp.run()
    print(searchHotels(city="Delhi", maxPrice=5000))