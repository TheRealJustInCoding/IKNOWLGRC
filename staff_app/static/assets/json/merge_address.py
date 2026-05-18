import json
import os

base_path = os.path.dirname(__file__)  # gets the current script directory

# Load region data
with open(os.path.join(base_path, 'region.json'), encoding='utf-8') as f:
    regions = {r['region_code']: r['region_name'] for r in json.load(f)}

# Load province data
with open(os.path.join(base_path, 'province.json'), encoding='utf-8') as f:
    provinces = {p['province_code']: {
        'province_name': p['province_name'],
        'psgc_code': p['psgc_code'],
        'region_code': p['region_code']
    } for p in json.load(f)}

# Load city data
with open(os.path.join(base_path, 'city.json'), encoding='utf-8') as f:
    cities = {c['city_code']: {
        'city_name': c['city_name'],
        'province_code': c['province_code']
    } for c in json.load(f)}

# Load barangay data
with open(os.path.join(base_path, 'barangay.json'), encoding='utf-8') as f:
    barangays = json.load(f)

# Merging logic
merged_addresses = []

for b in barangays:
    city = cities.get(b['city_code'], {})
    province = provinces.get(b['province_code'], {})
    region_code = province.get('region_code', '')
    region_name = regions.get(region_code, '')

    merged_addresses.append({
        'region': region_name,
        'province': province.get('province_name', ''),
        'city': city.get('city_name', ''),
        'barangay': b['brgy_name']
    })

# Save merged file
with open(os.path.join(base_path, 'ph_addresses.json'), 'w', encoding='utf-8') as f:
    json.dump(merged_addresses, f, indent=2, ensure_ascii=False)

print("✅ Merged JSON saved as ph_addresses.json")
