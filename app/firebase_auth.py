import app.firebase_admin
from app.firebase_admin import credentials, auth
from fastapi import HTTPException
from dotenv import load_dotenv
import os

load_dotenv()  # Load environment variables from .env file

# Fetch the correct environment variable
firebase_key_path = os.getenv("FIREBASE_ADMINSDK")
print('this is key path ', firebase_key_path)

if firebase_key_path is None:
    raise ValueError("FIREBASE_ADMINSDK environment variable not set!")

def initialize_firebase():
    if not app.firebase_admin._apps:
        cred = credentials.Certificate(firebase_key_path)
        app.firebase_admin.initialize_app(cred)

def verify_firebase_token(token: str):
    try:
        # Decoding the token
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
