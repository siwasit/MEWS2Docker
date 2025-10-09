from fastapi import Depends, FastAPI, HTTPException, APIRouter, Request, Response
from firebase_admin import auth
from google.oauth2 import service_account
from google.cloud import firestore
from app.firebase_auth import verify_firebase_token
import bcrypt
import firebase_admin
from firebase_admin import credentials
from app.model import Users, UserAuth, CustomToken
from app.firebase_config import FIREBASE_CONFIG

# Initialize Firebase
if not firebase_admin._apps:
    firebase_cred = credentials.Certificate(FIREBASE_CONFIG)
    firebase_admin.initialize_app(firebase_cred)

# def cancel_scheduler_job():
#     global scheduled_job
#     if scheduled_job:
#         scheduled_job.remove()  # Remove the scheduled job
#         print("Scheduler job has been cancelled.")

app = FastAPI()
router = APIRouter()

# Initialize Firestore with project and credentials
db = firestore.Client(
    project=FIREBASE_CONFIG["project_id"],
    credentials=service_account.Credentials.from_service_account_info(FIREBASE_CONFIG)
)

# SESSION_EXPIRE_TIME = 60 * 60 * 24 * 7  # 7 days in seconds
SESSION_EXPIRE_TIME = 60 * 60 * 24 * 7

def hash_password(password: str):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

@router.post("/signup")
async def signup(user: Users, user_data=Depends(verify_firebase_token)): 
    try:
        # Step 1: Manually create Firebase user with Custom UID
        firebase_user = auth.create_user(uid=user.nurse_id, password=user.password)

        # Step 2: Store user details in Firestore
        db.collection("users").document(user.nurse_id).set({
            "nurse_id": firebase_user.uid,
            "fullname": user.fullname,
            "password": hash_password(user.password),  # Hashed password
            "role": user.role  # Assign user role
        })

        # Step 3: Assign Custom Claims (Role)
        auth.set_custom_user_claims(firebase_user.uid, {"role": user.role})

        return {"message": "User created successfully", "firebase_uid": firebase_user.uid}
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/login")
async def login(user_auth: UserAuth, response: Response):
    try:
        # Step 1: Authenticate the user using UID and password
        user_doc = db.collection("users").document(user_auth.uid).get()
        
        if not user_doc.exists:
            raise HTTPException(status_code=404, detail="User not found")
        
        user = user_doc.to_dict()
        stored_hashed_password = user.get("password")

        # Step 2: Compare the password (hashed)
        if bcrypt.checkpw(user_auth.password.encode('utf-8'), stored_hashed_password.encode('utf-8')):
            
            # Step 3: Create a custom token (for authentication)
            custom_token = auth.create_custom_token(user_auth.uid)
            
            # Send the custom token back to the client
            return {"custom_token": custom_token.decode('utf-8')}
        
        else:
            raise HTTPException(status_code=400, detail="Invalid credentials")
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/verify_session_cookie")
async def verify_session_cookie(session_token: CustomToken):
    session_cookie = session_token.id_token
    if not session_cookie:
        raise HTTPException(status_code=401, detail="Unauthorized: No session cookie")

    try:
        decoded_claims = auth.verify_session_cookie(session_cookie, check_revoked=True)
        return decoded_claims
    except auth.InvalidSessionCookieError:
        raise HTTPException(status_code=401, detail="Session expired or invalid")
    
@router.post("/create-session-cookie")
async def create_session_cookie(custom_token: CustomToken, response: Response):
    try:
        # Step 1: Verify the custom token using Firebase's method to get an ID token
        auth.verify_id_token(custom_token.id_token)

        # Step 2: Create the session cookie using the Firebase ID token
        session_cookie = auth.create_session_cookie(custom_token.id_token, expires_in=SESSION_EXPIRE_TIME)

        # Step 3: Set session cookie in the response
        response.set_cookie(
            key="session",
            value=session_cookie,
            httponly=True,  # Prevents JavaScript access
            secure=True,    # Only send over HTTPS
            max_age=SESSION_EXPIRE_TIME
        )

        return {"session_cookie": session_cookie}
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# @router.post("/start-scheduler/")
# async def start_scheduler_endpoint(custom_token: CustomToken):
#     try:
#         # Verify the Firebase ID token
#         decoded_token = auth.verify_id_token(custom_token.id_token)
        
#         if not decoded_token:
#             raise HTTPException(status_code=400, detail="Refresh token not found for the user.")
        
#         # Start the scheduler to refresh the token every 55 minutes
#         start_scheduler(custom_token.id_token)

#         return {"message": "Scheduler started successfully."}
#     except Exception as e:
#         raise HTTPException(status_code=400, detail=f"Error starting scheduler: {str(e)}")

@router.post("/logout")
async def logout(response: Response, user_data=Depends(verify_firebase_token)):
    """
    Logs the user out by removing the session cookie, invalidating the ID token (if necessary),
    and cancelling the scheduler job if it's running.
    """
    try:
        # Securely delete the session cookie
        response.delete_cookie("session", path="/", httponly=True, secure=True, samesite="Strict")
        
        # You have the decoded token in `user_data` from the `verify_firebase_token` dependency
        uid = user_data.get("uid")

        # Optional: Invalidate the Firebase ID token manually (the ID token will expire in 1 hour)
        # Example: Uncomment the following line if you want to revoke the refresh token manually
        auth.revoke_refresh_tokens(uid)
        print(f"Token for UID {uid} would be revoked (if needed).")

        return {"message": "Logged out successfully."}
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Error logging out: {str(e)}")