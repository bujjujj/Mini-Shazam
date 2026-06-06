# mini_shazam

A full-stack audio recognition engine implementing the **Avery Wang algorithm** — the foundational DSP behind Shazam.

Features a React/Vite frontend and a serverless-ready FastAPI backend designed for Vercel. Matches noisy audio clips to a locally indexed song database using Short-Time Fourier Transforms (STFT), constellation mapping, and combinatorial hashing. Generates downloaded audio libraries, SQLite hash databases, and provides a fast O(1) audio matching API.

## Quick Start

```bash
# 1. Setup Backend Environment
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Setup Frontend Environment
npm install

# 3. Build Database & Run Locally
python download_library.py
python index_library.py

# Terminal 1: Run DSP Backend
uvicorn api.index:app --reload

# Terminal 2: Run React UI
npm run dev
```

**Outputs:**
- `data/library/*.mp3` – Clean audio files fetched via spotdl
- `api/shazam.db` – SQLite database containing song metadata and combinatorial audio fingerprints
- `Localhost UI (Vite)` – Interactive frontend for recording/uploading audio to test against the database

## Environment Variables

```bash
# Spotify API Credentials (for downloading tracks)
SPOTIPY_CLIENT_ID=your_client_id
SPOTIPY_CLIENT_SECRET=your_client_secret
SPOTIPY_REDIRECT_URI=http://localhost:8080

# Backend / API Configuration
PORT=8000
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Step-by-Step Setup & Execution

### 1. Download Audio Library

Uses Spotify playlists and `spotdl` to securely download a diverse dataset of MP3s to your local machine. Requires a valid `cookies.txt` file in the root directory.

```bash
python download_library.py
```

### 2. Fingerprint and Index Songs

Processes all MP3s in the library using `librosa` and `scipy`. Generates spectrograms, extracts peak frequencies, creates combinatorial hashes, and stores them in a local SQLite database accessible by Vercel serverless functions.

```bash
python index_library.py
```

### 3. Start the API Backend

Spins up the FastAPI server that handles audio ingestion and database matching. Run from the root directory so Vercel routing works locally.

```bash
uvicorn api.index:app --reload
```

### 4. Start the Frontend Application

Boots the React application using Vite. The Vite config is pre-configured to proxy `/api` requests to the local FastAPI instance on port 8000.

```bash
npm run dev
```

## Outputs Explained

**Data Library** (`data/library/`):
- Raw `.mp3` files downloaded based on the provided Spotify playlists

**Database File** (`api/shazam.db`):
- `songs` table: Maps a unique integer ID to the actual song filename
- `fingerprints` table: Stores the combinatorial hash, associated `song_id`, and time offset; indexed on `hash` for ultra-fast querying

**Match Results (API Response)**:
- Returns the matched song name when a clip is submitted
- A match is confirmed when a spike appears in an offset histogram, proving temporal alignment between the clip's hashes and the original track's hashes

## Architecture

- **Frontend**: Captures audio input and proxies requests to the backend server
- **Backend Ingestion**: FastAPI endpoint receives multipart audio form data
- **Spectrogram Generation**: Converts time-domain audio to the frequency domain via Short-Time Fourier Transform (STFT)
- **Constellation Mapping**: Extracts local maxima (amplitude peaks) to filter out background noise
- **Combinatorial Hashing**: Pairs an anchor peak with nearby target peaks to create robust fingerprints independent of time
- **Histogram Matching**: Compares user audio hashes to the database and uses offset calculations to prove temporal alignment

## Tech Stack

- **React.js & Vite**: Lightning-fast frontend UI development and bundling
- **FastAPI / Uvicorn**: High-performance, serverless-ready Python backend framework
- **librosa & scipy**: Core Digital Signal Processing (DSP) libraries for audio manipulation and FFT processing
- **SQLite**: Lightweight database for rapid, indexed hash lookups
- **spotipy & spotdl**: Utilities for securely fetching and formatting audio files from Spotify
- **Vercel**: Deployment configuration (`vercel.json`) optimized for serverless Python API routing
