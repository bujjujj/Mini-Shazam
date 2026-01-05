import os
import random
import spotipy
from spotipy.oauth2 import SpotifyOAuth
import tqdm
import subprocess
import time

# --- 1. CONFIGURATION ---
# Import your existing credentials
from config import SPOTIPY_CLIENT_ID, SPOTIPY_CLIENT_SECRET, SPOTIPY_REDIRECT_URI

OUTPUT_DIR = 'data/library'
COOKIE_FILE = 'cookies.txt' # Ensure this is in your root folder
MAX_SONGS_PER_PLAYLIST = 35 # Reduced to 35 as per your previous request

SOURCE_PLAYLISTS = {
    'mini_shazam_library': 'spotify:playlist:5ph0zF40yAuw05p5PyvHGT'
}

def download_audio_library():
    # Ensure output directory exists
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    # --- 2. AUTHENTICATION ---
    print("Connecting to Spotify...")
    sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
        client_id=SPOTIPY_CLIENT_ID,
        client_secret=SPOTIPY_CLIENT_SECRET,
        redirect_uri=SPOTIPY_REDIRECT_URI,
        scope="playlist-read-private"
    ))

    # --- 3. MAIN LOOP ---
    for label, playlist_id in SOURCE_PLAYLISTS.items():
        print(f"\n--- Fetching Playlist: '{label}' ---")
        
        try:
            results = sp.playlist_items(playlist_id)
            items = results['items']
            while results['next']:
                results = sp.next(results)
                items.extend(results['items'])
        except Exception as e:
            print(f"Error fetching {label}: {e}")
            continue

        # Random sample to get a variety of tracks
        if len(items) > MAX_SONGS_PER_PLAYLIST:
            random.seed(42)
            items = random.sample(items, MAX_SONGS_PER_PLAYLIST)

        for item in tqdm.tqdm(items, desc=f"Downloading '{label}'"):
            track = item.get('track')
            if not track: continue

            track_url = track['external_urls']['spotify']
            artist = track['artists'][0]['name']
            name = track['name']
            
            # Simple check: Does file already exist? 
            # (Note: spotdl also handles this internally, but this is faster)
            file_path = os.path.join(OUTPUT_DIR, f"{artist} - {name}.mp3")
            if os.path.exists(file_path):
                continue

            # --- 4. TRIGGER SPOTDL ---
            try:
                # We use absolute paths to prevent any "where did it go" confusion
                abs_output_path = os.path.abspath(OUTPUT_DIR)
                
                # Simplified output template to avoid path nesting issues
                output_template = f"{abs_output_path}/{{artist}} - {{title}}.{{output-ext}}"

                result = subprocess.run([
                    "spotdl", 
                    "download", track_url,
                    "--output", output_template,
                    "--format", "mp3",
                    "--cookie-file", COOKIE_FILE,
                    "--bitrate", "128k"
                ], check=True, capture_output=True, text=True)
                
                # Check if the file actually appeared
                # We wait a split second for the OS to register the file move
                time.sleep(0.5)
                
                # Scan directory to see if any new mp3 appeared
                files_now = os.listdir(OUTPUT_DIR)
                if not any(f.endswith('.mp3') for f in files_now):
                    print(f"\n[Warning] spotdl finished for {name}, but no MP3 found in {OUTPUT_DIR}")
                    # Print spotdl's internal error if you need to debug
                    # print(result.stderr) 

            except subprocess.CalledProcessError as e:
                print(f"\n[Error] spotdl failed for {name}: {e.stderr}")

    print("\n--- Library Download Complete ---")

if __name__ == '__main__':
    download_audio_library()