import json
import os

original_plants = set()
with open('cnps_list.txt', 'r') as file:
    for line in file:
        clean_name = line.strip()
        if clean_name:
            original_plants.add(clean_name)

found_plants = set()

with open('found_list.json', 'r') as file:
    found_data = json.load(file)
    for plant in found_data:
        found_plants.add(plant['scientific_name'])

if os.path.exists('recovered_list.json'):
    with open('recovered_list.json', 'r') as file:
        recovered_data = json.load(file)
        for plant in recovered_data:
            found_plants.add(plant['scientific_name'])

missing_plants = original_plants - found_plants

print("--- CROSS-CHECK RESULTS ---")
print(f"Original list: {len(original_plants)} plants")
print(f"Successfully scraped: {len(found_plants)} plants")
print(f"Total Missing: {len(missing_plants)} plants")
print("---------------------------\n")

if missing_plants:
    print("Here are the missing plants:")
    for plant in missing_plants:
        print(f"- {plant}")
else:
    print("Everything is accounted for!")