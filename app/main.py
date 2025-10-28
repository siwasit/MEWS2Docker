from fastapi import FastAPI, HTTPException, Header, Depends
# from firebase_auth import verify_firebase_token  # Firebase authentication
from app.firebase_db import get_firestore_db
from app.services import exportpage_service, user_authentication_service
from fastapi.responses import StreamingResponse, JSONResponse
import json
import asyncio

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

app.include_router(user_authentication_service.router, prefix="/authenticate", tags=["authenticate"])
app.include_router(exportpage_service.router, prefix="/expt-fetch", tags=["export"])
