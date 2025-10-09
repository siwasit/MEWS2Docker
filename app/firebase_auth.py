import datetime
import firebase_admin
import app
from firebase_admin import credentials, auth
from fastapi import HTTPException, Request
from app.firebase_config import FIREBASE_CONFIG

def initialize_firebase():
    if not app.firebase_admin._apps:
        cred = credentials.Certificate(FIREBASE_CONFIG)
        app.firebase_admin.initialize_app(cred)

async def verify_firebase_token(request: Request):
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")

    id_token = auth_header.split("Bearer ")[1]

    try:
        decoded_token = auth.verify_id_token(id_token)
        return decoded_token
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid Firebase ID token: {e}")
