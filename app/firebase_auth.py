import app.firebase_admin
from app.firebase_admin import credentials, auth
from fastapi import HTTPException
from app.firebase_config import FIREBASE_CONFIG


def initialize_firebase():
    if not app.firebase_admin._apps:
        cred = credentials.Certificate(FIREBASE_CONFIG)
        app.firebase_admin.initialize_app(cred)

def verify_firebase_token(token: str):
    try:
        # Decoding the token
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
