import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Email configuration
EMAIL_CONFIG = {
    "user": os.getenv("EMAIL_USER", "rajkavi754@gmail.com"),
    "password": os.getenv("EMAIL_PASS", "rasl idou wwaw ulux"),  # App password
    "smtp_server": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
    "imap_server": os.getenv("IMAP_SERVER", "imap.gmail.com"),
    "port": int(os.getenv("SMTP_PORT", "465"))
}

# Server configuration
SERVER_CONFIG = {
    "host": os.getenv("MCP_HOST", "0.0.0.0"),
    "port": int(os.getenv("MCP_PORT", "5001")),
    "debug": os.getenv("MCP_DEBUG", "False").lower() == "true"
}

# Base directory configuration
import platform
BASE_DIR = os.getenv("BASE_DIR", "C:/Desktop" if platform.system() == "Windows" else "/desktop")

print(f"Email configuration loaded. User: {EMAIL_CONFIG['user']}")
print(f"Server will run on {SERVER_CONFIG['host']}:{SERVER_CONFIG['port']}")
print(f"Base directory: {BASE_DIR}")