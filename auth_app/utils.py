from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    return x_forwarded_for.split(',')[0] if x_forwarded_for else request.META.get('REMOTE_ADDR')

def get_device_info(request):
    user_agent = request.META.get('HTTP_USER_AGENT', 'Unknown')
    return JsonResponse({'user_agent': user_agent, 'ip_address': get_client_ip(request)})

@csrf_exempt
def save_location(request):
    if request.method == "POST":
        data = json.loads(request.body)
        latitude = data.get("latitude")
        longitude = data.get("longitude")
        
        # Print the location in the terminal
        print("\n🔹 USER LOCATION RECEIVED 🔹")
        print(f"🌍 Latitude: {latitude}")
        print(f"🌍 Longitude: {longitude}")
        
        # (Optional) Generate a Google Maps link
        google_maps_url = f"https://www.google.com/maps?q={latitude},{longitude}"
        print(f"📍 Google Maps Link: {google_maps_url}\n")
        
        return JsonResponse({"message": "Location saved!", "google_maps": google_maps_url})
    
    return JsonResponse({"error": "Invalid request"}, status=400)
