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

# async def refresh_firebase_token(user_refresh_token: str, api_key: str):
#     print("Refreshing Firebase Token...")
#     url = f"https://securetoken.googleapis.com/v1/token?key={api_key}"

#     data = {
#         "grant_type": "refresh_token",
#         "refresh_token": user_refresh_token
#     }

#     headers = {
#         "Content-Type": "application/x-www-form-urlencoded"
#     }

#     async with httpx.AsyncClient() as client:
#         response = await client.post(url, data=data, headers=headers)
       
#         if response.status_code == 200:
#             token_info = response.json()
#             new_id_token = token_info["id_token"]
#             new_refresh_token = token_info["refresh_token"]
#             print("New ID Token:", new_id_token[:30], "...")
#             print("New Refresh Token:", new_refresh_token[:30], "...")
            
#             # Return the new refresh token to update the stored one
#             return new_refresh_token
#         else:
#             print("Failed to refresh token:", response.text)
#             return None

# async def refresh_job(latest_refresh_token: str):
#     new_refresh_token = await refresh_firebase_token(latest_refresh_token, FIREBASE_API_KEY)
    
#     if new_refresh_token:
#         latest_refresh_token = new_refresh_token
#     return latest_refresh_token

# def start_scheduler(user_refresh_token: str):
#     # Initialize the scheduler
#     scheduler = AsyncIOScheduler()

#     # This will store the latest refresh token
#     latest_refresh_token = user_refresh_token

#     # Define the job that will refresh the token every 55 minutes
#     async def refresh_task():
#         nonlocal latest_refresh_token
#         latest_refresh_token = await refresh_job(latest_refresh_token)

#         new_refresh_token = await refresh_firebase_token(latest_refresh_token, FIREBASE_API_KEY)

#         if new_refresh_token:
#             print(f"[{datetime.datetime.now()}] New refresh token received: {new_refresh_token[:30]}...")
#             latest_refresh_token = new_refresh_token
#         else:
#             print(f"[{datetime.datetime.now()}] Failed to refresh token.")
        
#         execution_count += 1

#         # Stop the job after 3 executions
#         if execution_count >= 3:
#             print("Task executed 3 times. Stopping scheduler...")
#             scheduler.remove_job(refresh_task)  # Remove job to stop further executions

#     # scheduler.add_job(
#     #     refresh_task,  # Call the asynchronous function to refresh the token
#     #     "interval",
#     #     seconds=10,  # Set to 10 seconds
#     #     end_date=datetime.datetime.now() + datetime.timedelta(days=7)
#     # )
#     scheduler.add_job(
#         refresh_task,  # Call the asynchronous function to refresh the token
#         "interval",
#         seconds=10,  # Set to 10 seconds
#         max_instances=1,  # Prevent concurrent executions of the same job
#         end_date=datetime.datetime.now() + datetime.timedelta(seconds=30)  # Run for 30 seconds (3 executions)
#     )

#     # Start the scheduler
#     scheduler.start()