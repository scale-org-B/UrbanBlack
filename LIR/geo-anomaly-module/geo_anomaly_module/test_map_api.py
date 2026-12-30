from src.services.map_service import get_route

print("Testing map API route...")
route = get_route((18.5204, 73.8567), (18.5310, 73.8440))

if route:
    print("✅ Route retrieved successfully")
    print(f"Route data: {route[:100] if len(str(route)) > 100 else route}")
else:
    print("❌ Route is None - API issue")
