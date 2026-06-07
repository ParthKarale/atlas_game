from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import difflib
import random
import geonamescache
import unicodedata
import re

app = FastAPI()

# THIS IS THE CORS BLOCK THAT WENT MISSING!
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PLACES_DB = {} 

def clean_string(text):
    """Removes accents (Ã -> A), spaces, and punctuation from strings."""
    text = ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')
    text = text.lower()
    text = re.sub(r'[^a-z]', '', text)
    return text

def load_database():
    gc = geonamescache.GeonamesCache()
    
    # Continents
    PLACES_DB['asia'] = {"name": "Asia", "lat": 34.0, "lng": 100.0, "population": 1000000000}
    PLACES_DB['europe'] = {"name": "Europe", "lat": 51.0, "lng": 10.0, "population": 1000000000}
    PLACES_DB['africa'] = {"name": "Africa", "lat": 8.7, "lng": 20.9, "population": 1000000000}
    PLACES_DB['northamerica'] = {"name": "North America", "lat": 54.5, "lng": -105.2, "population": 1000000000}
    PLACES_DB['southamerica'] = {"name": "South America", "lat": -8.7, "lng": -60.9, "population": 1000000000}
    PLACES_DB['australia'] = {"name": "Australia", "lat": -25.2, "lng": 133.7, "population": 1000000000}

    # Countries
    for country in gc.get_countries().values():
        clean_name = clean_string(country['name'])
        PLACES_DB[clean_name] = {"name": country['name'], "lat": None, "lng": None, "population": 50000000}
        
    # Major Cities
    for city in gc.get_cities().values():
        if city['population'] >= 150000:
            clean_name = clean_string(city['name'])
            
            # Ensure we don't overwrite countries with cities of the same name
            if clean_name not in PLACES_DB or PLACES_DB[clean_name].get("lat") is None:
                PLACES_DB[clean_name] = {
                    "name": city['name'],
                    "lat": city['latitude'],
                    "lng": city['longitude'],
                    "population": city['population']
                }

    print(f"🌍 Database optimized! Loaded {len(PLACES_DB)} places with map coordinates.")

load_database()

@app.get("/")
def read_root():
    return {"message": "🌍 Atlas Game Server is running!"}

@app.get("/validate/{word}")
def validate_word(word: str):
    clean_word = clean_string(word)
    
    if clean_word in PLACES_DB:
        place = PLACES_DB[clean_word]
        return {"word": clean_word, "is_valid": True, "corrected": False, "lat": place["lat"], "lng": place["lng"]}
    
    close_matches = difflib.get_close_matches(clean_word, PLACES_DB.keys(), n=1, cutoff=0.8)
    if close_matches:
        corrected_word = close_matches[0]
        place = PLACES_DB[corrected_word]
        return {"word": corrected_word, "is_valid": True, "corrected": True, "lat": place["lat"], "lng": place["lng"]}

    return {"word": clean_word, "is_valid": False}

@app.get("/bot-move/{letter}")
def get_bot_move(letter: str, used_words: str = "", difficulty: str = "easy"):
    letter = letter.lower()
    used_list = used_words.split(",") if used_words else []
    
    available_keys = [k for k in PLACES_DB.keys() if k.startswith(letter) and k not in used_list]
    
    if not available_keys:
        return {"word": None}
        
    available_keys.sort(key=lambda k: PLACES_DB[k]["population"], reverse=True)
    
    if difficulty == "easy":
        pool_size = min(5, len(available_keys))
        chosen_key = random.choice(available_keys[:pool_size])
    else:
        available_keys.sort(key=len, reverse=True)
        chosen_key = available_keys[0]
        
    place = PLACES_DB[chosen_key]
    return {"word": chosen_key, "lat": place["lat"], "lng": place["lng"]}