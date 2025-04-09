from fastapi import Depends, FastAPI, HTTPException, APIRouter
from app.firebase_auth import verify_firebase_token
from app.firebase_db import get_firestore_db
from app.model import Users, UserUpdate
from fastapi.responses import JSONResponse
import firebase_admin
from firebase_admin import credentials, auth
from firebase_admin import firestore
import bcrypt # type: ignore

app = FastAPI()
router = APIRouter()

USER_NOT_FOUND_ERROR = "User not found"

def hash_password(password: str):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

@router.get("/account_load/{user_id}")
def account_load(user_id: str, user_data=Depends(verify_firebase_token)):
    db = get_firestore_db()
    user_ref = db.collection("users").document(user_id)
    user_doc = user_ref.get()

    if not user_doc.exists:
        raise HTTPException(status_code=404, detail=USER_NOT_FOUND_ERROR)

    # ✅ Use a different name to avoid reassigning 'user_data'
    user_info = {"id": user_doc.id, **user_doc.to_dict()}

    # Return the response with proper UTF-8 encoding
    return JSONResponse(content=user_info, headers={"Content-Type": "application/json; charset=utf-8"})


@router.get("/users_load/{admin_id}")
def users_load(admin_id: str, user_data=Depends(verify_firebase_token)): # ✅
    db = get_firestore_db()

    # ตรวจสอบสิทธิ์จาก role ใน collection users
    admin_ref = db.collection("users").document(admin_id).get()
    admin_data = admin_ref.to_dict()

    if not admin_data or admin_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Permission denied")

    # โหลดข้อมูล users ทั้งหมด
    users_ref = db.collection("users").stream()
    users_list = [{"id": user.id, **user.to_dict()} for user in users_ref if user.id != admin_id]

    if not users_list:
        raise HTTPException(status_code=404, detail="No users found")

    return {"data": users_list}

@router.get("/get_user_data/{user_id}") 
async def get_user_data(user_id: str, user_data=Depends(verify_firebase_token)):  # ✅
    db = get_firestore_db()
    user_ref = db.collection("users").document(user_id)
    user_doc = user_ref.get()
    
    if not user_doc.exists:
        raise HTTPException(status_code=404, detail="Users not found")
    
    return {"id": user_doc.id, **user_doc.to_dict()}

@router.post("/save_user/{uid}")
async def save_user(uid: str, user_update: Users, user_data=Depends(verify_firebase_token)):
    user = user_update
    # nurse_id = user_update.nurse_id

    # Check if password is in the model and hash it if it exists
    if user.password:
        user.password = hash_password(user.password)

    db = get_firestore_db()
    users_query = db.collection("users").where("nurse_id", "==", uid).limit(1)
    results = list(users_query.stream())
    print(results)

    if not results:
        raise HTTPException(status_code=404, detail=USER_NOT_FOUND_ERROR)

    user_ref = results[0].reference
    user_ref.update(user.model_dump())  # Update the user data with the hashed password

    return {"message": "User updated successfully"}

@router.delete("/del_user/{user_id}") #แก้ไขแล้ว
async def del_user(user_id: str, user_data=Depends(verify_firebase_token)):
    db = get_firestore_db()
    users_query = db.collection("users").where("nurse_id", "==", user_id)
    users = users_query.stream()  # Stream returns an iterator over matching documents

    # Convert iterator to a list
    users_list = list(users)

    if not users_list:
        raise HTTPException(status_code=404, detail=USER_NOT_FOUND_ERROR)

    # Delete all matching users
    for user_doc in users_list:
        user_doc.reference.delete()

    try:
        # Try to find the Firebase UID from the Firestore document or use another method
        # Assuming `user_doc.id` or another field contains the Firebase UID
        firebase_uid = users_list[0].id  # If the Firestore doc ID is the Firebase UID
        # You can change this to your specific UID field if needed

        # Delete user from Firebase Authentication
        auth.delete_user(firebase_uid)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting Firebase user: {str(e)}")


    return {"message": "User(s) deleted successfully"}