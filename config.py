# config.py
import os

# Project root = directory one level up from the current file's directory
PROJ_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJ_DIR, "data")

SPOTIPY_CLIENT_ID = os.getenv("SPOTIPY_CLIENT_ID")
SPOTIPY_CLIENT_SECRET = os.getenv("SPOTIPY_CLIENT_SECRET")
SPOTIPY_REDIRECT_URI = os.getenv("SPOTIPY_REDIRECT_URI")

FFMPEG_PATH = r"C:\FFmpeg\bin\ffmpeg.exe"

""" LASTFM_API_KEY = os.getenv("LASTFM_API_KEY")
LASTFM_API_SECRET = os.getenv("LASTFM_API_KEY")
LASTFM_PSWD = os.getenv("LASTFM_PSWD")
USERNAME = "bujjujj"
PASSWORD_HASH = pylast.md5(LASTFM_PSWD) """