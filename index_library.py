import os
import sqlite3
from api.index import get_fingerprints

# Ensure the DB is created inside the 'api' folder so Vercel finds it
DB_PATH = os.path.join("api", "shazam.db")
LIBRARY_PATH = os.path.join("data", "library")

def init_db_if_needed():
    """
    Creates the database tables if they don't exist.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create Tables
    cursor.execute('CREATE TABLE IF NOT EXISTS songs (id INTEGER PRIMARY KEY, name TEXT)')
    cursor.execute('CREATE TABLE IF NOT EXISTS fingerprints (hash INTEGER, song_id INTEGER, offset INTEGER)')
    
    # Create Index for fast searching
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_hash ON fingerprints (hash)')
    
    conn.commit()
    return conn

def finalize_library():
    # 1. Initialize DB
    conn = init_db_if_needed()
    cursor = conn.cursor()
    
    # 2. Check what is already indexed
    cursor.execute("SELECT name FROM songs")
    existing_songs = {row[0] for row in cursor.fetchall()}

    # 3. Find MP3s
    if not os.path.exists(LIBRARY_PATH):
        print(f"Error: {LIBRARY_PATH} does not exist.")
        return

    files = [f for f in os.listdir(LIBRARY_PATH) if f.endswith('.mp3')]
    print(f"Found {len(files)} MP3s to process...")
    
    for filename in files:
        if filename in existing_songs:
            print(f"Skipping {filename} (Already indexed)")
            continue
            
        print(f"Fingerprinting: {filename}")
        path = os.path.join(LIBRARY_PATH, filename)
        
        try:
            # Generate hashes
            hashes = get_fingerprints(path)
            
            if not hashes:
                print(f" -> Warning: No hashes generated for {filename}. File might be too short or silent.")
                continue

            # Save Song Name
            cursor.execute('INSERT INTO songs (name) VALUES (?)', (filename,))
            song_id = cursor.lastrowid
            
            # Save Fingerprints
            data = [(h, song_id, offset) for h, offset in hashes]
            cursor.executemany('INSERT INTO fingerprints VALUES (?, ?, ?)', data)
            conn.commit()
            
            print(f" -> Success! Added to database.")
            
            # --- SAFE MODE: DELETION DISABLED ---
            # os.remove(path) 
            # ------------------------------------
            
        except Exception as e:
            print(f"Error processing {filename}: {e}")

    print(f"--- Database ready at {DB_PATH} ---")

if __name__ == "__main__":
    finalize_library()