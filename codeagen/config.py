import os

from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.environ["BASE_URL"]
API_KEY = os.environ["API_KEY"]
MODEL = os.environ.get("MODEL", "deepseek/deepseek-v4-flash")
