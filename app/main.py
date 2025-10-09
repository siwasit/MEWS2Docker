from fastapi import FastAPI, HTTPException, Header, Depends
# from firebase_auth import verify_firebase_token  # Firebase authentication
from app.firebase_db import get_firestore_db
from app.services import exportpage_service, homepage_service, notificationpage_service, settingpage_service, user_authentication_service
from fastapi.responses import StreamingResponse, JSONResponse
import json
import asyncio

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

app.include_router(homepage_service.router, prefix="/home-fetch", tags=["home"])
app.include_router(user_authentication_service.router, prefix="/authenticate", tags=["authenticate"])
app.include_router(notificationpage_service.router, prefix="/noti-fetch", tags=["notification"])
app.include_router(exportpage_service.router, prefix="/expt-fetch", tags=["export"])
app.include_router(settingpage_service.router, prefix="/sett-fetch", tags=["setting"])
