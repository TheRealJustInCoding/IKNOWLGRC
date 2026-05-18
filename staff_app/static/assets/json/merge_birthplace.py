import json
import os
import re

# Function to remove text within parentheses
def clean_name(name):
    return re.sub(r'\s*\([^)]*\)', '', name).strip()

base_path = os.path.dirname(__file__)  # current script directory

# Load region data
with open(os.path.join(base_path, 'region.json'), encoding='utf-8') as f:
    regions = {
        r['region_code']: clean_name(r['region_name'])
        for r in json.load(f)
    }

# Load province data
with open(os.path.join(base_path, 'province.json'), encoding='utf-8') as f:
    provinces = {
        p['province_code']: {
            'province_name': clean_name(p['province_name']),
            'psgc_code': p['psgc_code'],
            'region_code': p['region_code']
        }
        for p in json.load(f)
    }

# Load city data
with open(os.path.join(base_path, 'city.json'), encoding='utf-8') as f:
    cities = {
        c['city_code']: {
            'city_name': clean_name(c['city_name']),
            'province_code': c['province_code']
        }
        for c in json.load(f)
    }

# Load barangay data (only to extract city and province codes)
with open(os.path.join(base_path, 'barangay.json'), encoding='utf-8') as f:
    barangays = json.load(f)

# Merging logic without barangay and avoiding duplicates
merged_addresses = set()

for b in barangays:
    city = cities.get(b['city_code'], {})
    province = provinces.get(b['province_code'], {})
    region_code = province.get('region_code', '')
    region_name = regions.get(region_code, '')

    entry = (
        region_name,
        province.get('province_name', ''),
        city.get('city_name', '')
    )
    merged_addresses.add(entry)  # Use a set to avoid duplicates

# Convert set back to list of dicts
output = [
    {
        'region': region,
        'province': province,
        'city': city
    }
    for region, province, city in sorted(merged_addresses)
]

# Save cleaned file
with open(os.path.join(base_path, 'birthplace.json'), 'w', encoding='utf-8') as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print("✅ Cleaned JSON without barangays saved as birthplace.json")
