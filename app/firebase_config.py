import os

if os.getenv("mewsprojectapi") is None:
    # You're in local dev, load from .env
    from dotenv import load_dotenv
    load_dotenv()


# Firebase configuration
FIREBASE_CONFIG = {
    "type": "service_account",
    "project_id": os.getenv("FIREBASE_PROJECT_ID"),
    "private_key_id": os.getenv("FIREBASE_PRIVATE_KEY_ID"),
    "private_key": os.getenv("FIREBASE_PRIVATE_KEY", "").replace("\\n", "\n"),
    "client_email": os.getenv("FIREBASE_CLIENT_EMAIL"),
    "client_id": os.getenv("FIREBASE_CLIENT_ID"),
    "auth_uri": os.getenv("FIREBASE_AUTH_URI"),
    "token_uri": os.getenv("FIREBASE_TOKEN_URI"),
    "auth_provider_x509_cert_url": os.getenv("FIREBASE_AUTH_PROVIDER_X509_CERT_URL"),
    "client_x509_cert_url": os.getenv("FIREBASE_CLIENT_X509_CERT_URL"),
    "universe_domain": os.getenv("FIREBASE_UNIVERSE_DOMAIN")
}

# Validate required fields
required_fields = ["project_id", "private_key", "client_email"]
missing_fields = [field for field in required_fields if not FIREBASE_CONFIG.get(field)]
if missing_fields:
    raise ValueError(f"Missing required Firebase configuration fields: {', '.join(missing_fields)}") 