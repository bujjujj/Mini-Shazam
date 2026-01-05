import os
import sys
import sqlite3
import numpy as np
import librosa
from scipy.ndimage import maximum_filter
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import tempfile  # <--- Added this

# --- CONFIGURATION ---
# 1. Force FFmpeg path for Windows (Adjust if your path is different)
# If 'where ffmpeg' gave you a path, uncomment and use it here:
# os.environ["PATH"] += os.pathsep + r"C:\ffmpeg\bin"

app = FastAPI()

# Allow React to talk to Python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Database Path Logic (Works on Windows & Linux)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'shazam.db')

# --- AVERY WANG ALGORITHM ---
SAMPLING_RATE = 11025
FFT_WINDOW_SIZE = 2048
HOP_SIZE = 512
PEAK_NEIGHBORHOOD_SIZE = 20
FAN_OUT = 15

def get_fingerprints(audio_path):
    # Load audio
    try:
        y, _ = librosa.load(audio_path, sr=SAMPLING_RATE)
    except Exception as e:
        print(f"Librosa load error: {e}")
        return []

    S = np.abs(librosa.stft(y, n_fft=FFT_WINDOW_SIZE, hop_length=HOP_SIZE))
    S = librosa.amplitude_to_db(S)
    
    local_max = (maximum_filter(S, size=PEAK_NEIGHBORHOOD_SIZE) == S)
    local_max &= (S > 10) 
    
    freqs, times = np.where(local_max)
    peaks = sorted(zip(times, freqs))
    
    hashes = []
    for i in range(len(peaks)):
        for j in range(1, FAN_OUT):
            if (i + j) < len(peaks):
                # --- CRITICAL FIX: CAST TO INT ---
                t1 = int(peaks[i][0])
                f1 = int(peaks[i][1])
                t2 = int(peaks[i + j][0])
                f2 = int(peaks[i + j][1])
                
                dt = t2 - t1
                if 0 < dt < 200:
                    h = (f1 << 20) | (f2 << 10) | dt
                    hashes.append((h, t1))
    return hashes

# --- API ENDPOINTS ---

@app.get("/api/health")
def health_check():
    return {"status": "ok", "database": DB_PATH}

@app.post("/api/identify")
async def identify(file: UploadFile = File(...)):
    # 3. CROSS-PLATFORM TEMP FILE HANDLING
    # This creates a temp file that works on Windows AND Linux
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(await file.read())
        temp_path = tmp.name  # e.g., C:\Users\Happy\AppData\Local\Temp\tmp123.wav

    try:
        sample_hashes = get_fingerprints(temp_path)
        
        # Clean up temp file immediately
        os.remove(temp_path)

        if not sample_hashes:
            return {"song": "Silence / No Music Detected", "confidence": 0}

        # Database Query
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        placeholders = ','.join(['?'] * len(sample_hashes))
        h_vals = [h[0] for h in sample_hashes]
        
        # If no hashes match at all, fail early
        if not h_vals:
             return {"song": "No match found", "confidence": 0}

        cursor.execute(f"SELECT song_id, offset, hash FROM fingerprints WHERE hash IN ({placeholders})", h_vals)
        hits = cursor.fetchall()
        
        song_scores = {}
        for song_id, song_offset, h_val in hits:
            for h_sample, sample_offset in sample_hashes:
                if h_sample == h_val:
                    diff = song_offset - sample_offset
                    song_scores.setdefault(song_id, {}).setdefault(diff, 0)
                    song_scores[song_id][diff] += 1

        best_song_id = None
        highest_alignment = 0
        
        for sid, diffs in song_scores.items():
            m = max(diffs.values())
            if m > highest_alignment:
                highest_alignment = m
                best_song_id = sid

        # Confidence Threshold (Adjust if matches are too strict)
        if best_song_id and highest_alignment > 5: 
            cursor.execute("SELECT name FROM songs WHERE id = ?", (best_song_id,))
            result = cursor.fetchone()
            name = result[0] if result else "Unknown"
            
            # Remove the ".mp3" extension for a cleaner UI
            clean_name = name.replace(".mp3", "").replace("lyrics", "").replace("official audio", "")
            return {"song": clean_name, "confidence": highest_alignment}
        
        return {"song": "No match found", "confidence": highest_alignment}

    except Exception as e:
        print(f"Server Error: {e}")
        return {"song": "Error analyzing audio"}