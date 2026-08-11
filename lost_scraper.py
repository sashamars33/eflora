import time
import json
from bs4 import BeautifulSoup
import requests
from selenium import webdriver

# 1. READ FROM JSON INSTEAD OF TXT
# This turns your JSON file into a list of dictionaries
with open('still_lost_list.json', 'r') as file:
    target_plants = json.load(file)

# 2. UPDATE BASE URL TO USE TID
base_url = "https://ucjeps.berkeley.edu/eflora/eflora_display.php?tid="

recovered_list = []
still_lost_list = []

print("Starting Chrome...")
driver = webdriver.Chrome() 
driver.set_page_load_timeout(30) # Added this back in for protection!

# 3. TRIGGER SECURITY CHECK USING THE FIRST PLANT'S TID
first_plant_url = base_url + str(target_plants[0]['tid'])
print("Going to the first page to trigger the security check...")
driver.get(first_plant_url)

input("\n⚠️ Please solve the verification in the Chrome window, then press ENTER here to continue...\n")

# 4. LOOP THROUGH THE DICTIONARIES
# Because target_plants is now JSON, 'plant' is a dictionary, not just a string
for plant in target_plants:
    
    plant_name = plant['scientific_name']
    plant_tid = plant['tid']
    
    # Construct the URL using the TID instead of the formatted name
    target_url = base_url + str(plant_tid)
    print(f"Scraping: {plant_name} (TID: {plant_tid})...")

    plant_data = {
        "scientific_name": plant_name,
        "tid": plant_tid, # Good practice to keep the ID in your final data
        "genus": None,
        "species": None,
        "family": None,
        "common_name": None,
        "body_text": None,
        "photo_urls": [], 
    }

    taxa_needed = {
         "scientific_name": plant_name,
         "tid": plant_tid
    }

    # SEPARATE SELENIUM TRY/EXCEPT BLOCK
    try:
        driver.get(target_url)
    except Exception as e:
        print(f"⚠️ Skipping {plant_name} - Jepson page took too long to load.")
        still_lost_list.append(taxa_needed)
        continue

    soup = BeautifulSoup(driver.page_source, 'html.parser')

    description_tag = soup.find('div', class_='bodyText')
    if description_tag:
        plant_data["body_text"] = description_tag.decode_contents()
        recovered_list.append(plant_data)
    else:
        print(f"⚠️ No description found for {plant_name}.")
        still_lost_list.append(taxa_needed) 

    # --- GBIF API BLOCK (Still uses name, since GBIF needs the name) ---
    if ' ' in plant_name:
        api_formatted_name = plant_name.replace(' ', '%20')
        gbif_url = f"https://api.gbif.org/v1/occurrence/search?scientificName={api_formatted_name}&mediaType=StillImage&limit=1"

        try:
            for attempt in range(3):
                api_response = requests.get(gbif_url)
                
                if api_response.status_code == 200:
                    break 
                elif api_response.status_code == 503:
                    print(f"⚠️ GBIF server busy (503). Waiting 5 seconds... (Attempt {attempt + 1}/3)")
                    time.sleep(5)
                else:
                    print(f"API Error {api_response.status_code} for {plant_name}")
                    break

            if api_response.status_code == 200:
                api_data = api_response.json()
                if api_data.get('results'):
                    first_result = api_data['results'][0]
                    plant_data["family"] = first_result.get('family')
                    plant_data["genus"] = first_result.get('genus')
                    plant_data["species"] = first_result.get('species')
                    plant_data["common_name"] = first_result.get('vernacularName') 

                    if first_result.get('media'):
                        for item in first_result['media']:
                            if item.get('type') == 'StillImage' and item.get('identifier'):
                                plant_data["photo_urls"].append(item.get('identifier'))

        # PROPER GBIF ERROR BLOCK
        except Exception as e:
            print(f"Could not fetch API data for {plant_name}: {e}")
            
    else:
        print(f"No Space in name ({plant_name}), skipping GBIF API call.")
   
    time.sleep(3) 

    # 5. INCREMENTAL SAVING (Moved back inside the loop!)
    # This will overwrite the file with the growing lists after every plant
    with open('recovered_ii_list.json', 'w', encoding='utf-8') as json_file:
        json.dump(recovered_list, json_file, indent=4)

    with open('still_lost_list.json', 'w', encoding='utf-8') as json_file:
        json.dump(still_lost_list, json_file, indent=4)


# 6. Close the browser
driver.quit()
print("Scraping complete!")