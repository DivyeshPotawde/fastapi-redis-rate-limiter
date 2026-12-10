
import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Redis connection URL
REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0"
)

# Demo API keys for local development
API_KEYS = {
    "demo-user-101-key": {
        "user_id": "user_101",
        "role": "user",
    },
    "demo-user-102-key": {
        "user_id": "user_102",
        "role": "user",
    },
    "demo-user-103-key": {
        "user_id": "user_103",
        "role": "user",
    },
    "demo-user-104-key": {
        "user_id": "user_104",
        "role": "user",
    },
    "demo-user-105-key": {
        "user_id": "user_105",
        "role": "user",
    },
    "demo-admin-key": {
        "user_id": "admin",
        "role": "admin",
    },
}

# Default rate limit for a user
DEFAULT_RATE_LIMIT = 10

# Default window duration in seconds
DEFAULT_WINDOW_SECONDS = 60
