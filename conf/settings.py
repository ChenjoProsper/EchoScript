import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "EchoScript"
APP_VERSION = "0.1.0"

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")