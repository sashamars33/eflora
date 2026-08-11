import time
import json
from bs4 import BeautifulSoup
import requests
from selenium import webdriver

target_plants = []
with open('cnps_list.txt', 'r') as file:
    for line in file:
        clean_name = line.strip()
        if clean_name:
            target_plants.append(clean_name)

base_url = "https://ucjeps.berkeley.edu/eflora/eflora_display.php?name="
found_list = []
lost_list = []

print("Starting Chrome...")
driver = webdriver.Chrome() 

first_plant_url = base_url + target_plants[0].replace(' ', '+')
print("Going to the first page to trigger the security check...")
driver.get(first_plant_url)


input("\n⚠️ Please solve the verification in the Chrome window, then press ENTER here to continue...\n")


for plant_name in target_plants:
    
    url_formatted_name = plant_name.replace(' ', '+')
    target_url = base_url + url_formatted_name
    print(f"Scraping: {plant_name}...")

    plant_data = {
        "scientific_name": plant_name,
        "genus": None,
        "species": None,
        "family": None,
        "common_name": None,
        "body_text": None,
        "photo_urls": [], 
    }

    taxa_needed = {
         "scientific_name": plant_name    
    }

    driver.get(target_url)

    soup = BeautifulSoup(driver.page_source, 'html.parser')

    description_tag = soup.find('div', class_='bodyText')
    if description_tag:
            plant_data["body_text"] = description_tag.decode_contents()
            found_list.append(plant_data)
    else:
        print(f"⚠️ No description found for {plant_name}.")
        lost_list.append(taxa_needed) 

        # --- NEW: PING THE GBIF API FOR A PHOTO ---
    # 1. Format the name for the API (replace spaces with %20 for API URLs)
    if ' ' in plant_name:
        api_formatted_name = plant_name.replace(' ', '%20')
        gbif_url = f"https://api.gbif.org/v1/occurrence/search?scientificName={api_formatted_name}&mediaType=StillImage&limit=1"

        try:
            # --- NEW: Retry Logic for 503 Errors ---
            for attempt in range(3):
                api_response = requests.get(gbif_url)
                
                if api_response.status_code == 200:
                    # Success! Break out of the retry loop
                    break 
                elif api_response.status_code == 503:
                    print(f"⚠️ GBIF server busy (503). Waiting 5 seconds... (Attempt {attempt + 1}/3)")
                    time.sleep(5)
                else:
                    # If it's a different error (like 404), print it and stop trying
                    print(f"API Error {api_response.status_code} for {plant_name}")
                    break
            # ---------------------------------------

            # Only try to read the JSON if we successfully got a 200 OK response
            if api_response.status_code == 200:
                api_data = api_response.json()

                # Check if the API returned any results at all
                if api_data.get('results'):
                    # Isolate the first result in the data
                    first_result = api_data['results'][0]

                    # 1. Safely extract the text fields
                    plant_data["family"] = first_result.get('family')
                    plant_data["genus"] = first_result.get('genus')
                    plant_data["species"] = first_result.get('species')
                    plant_data["common_name"] = first_result.get('vernacularName') 

                    # 2. Extract an ARRAY of photo URLs
                    if first_result.get('media'):
                        for item in first_result['media']:
                            if item.get('type') == 'StillImage' and item.get('identifier'):
                                plant_data["photo_urls"].append(item.get('identifier'))

        except Exception as e:
            print(f"⚠️ Skipping {plant_name} - Page took too long to load or network failed.")
            lost_list.append(taxa_needed)
            continue
    else:
        print("No Space in name, skipping GBIF API call.")
   
    
    
    time.sleep(3) 

# 6. Close the browser and save
driver.quit()

with open('found_list.json', 'w', encoding='utf-8') as json_file:
    json.dump(found_list, json_file, indent=4)

with open('lost_list.json', 'w', encoding='utf-8') as json_file:
    json.dump(lost_list, json_file, indent=4)

print("Scraping complete!")


