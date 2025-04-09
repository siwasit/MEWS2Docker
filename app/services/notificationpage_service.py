from fastapi import APIRouter, HTTPException, Depends, Header # type: ignore
from app.firebase_auth import verify_firebase_token
from app.firebase_db import get_firestore_db
from datetime import datetime, timedelta, timezone
import json
from typing import Any
from app.model import MEWSHandling, InspectionsNote, NoteRequest, NotificationSchedule
import pytz

router = APIRouter()

def ensure_utf8(data: Any):
    if isinstance(data, dict):
        return {k: ensure_utf8(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [ensure_utf8(item) for item in data]
    elif isinstance(data, str):
        return data.encode("utf-8", errors="replace").decode("utf-8")
    else:
        return data

@router.get('/load_take_in/{user_id}')
def load_take_in(user_id: str, user_data=Depends(verify_firebase_token)): #✅
    db = get_firestore_db()
    
    # Fetch user links for the nurse
    user_link_docs = db.collection('patient_user_links').where("user_id", "==", user_id).stream()
    patient_ids = [doc.to_dict().get('patient_id') for doc in user_link_docs if doc.to_dict().get('patient_id')]

    if not patient_ids:
        raise HTTPException(status_code=404, detail='No patients found for this nurse')

    patient_data_list = []
    for patient_id in patient_ids:
        # Fetch patient data
        patient_doc_ref = db.collection('patients').document(patient_id)
        patient_doc = patient_doc_ref.get()

        if patient_doc.exists:
            patient_data = patient_doc.to_dict()
        else:
            continue  # No patient found for this patient_id, skip

        # Fetch MEWS data for the patient
        mews_docs = db.collection('mews').where('patient_id', '==', patient_id).stream()
        mews_data = [doc.to_dict() for doc in mews_docs]

        # # Fetch InspectionNotes for the patient
        # inspection_docs = db.collection('inspection_notes').where('patient_id', '==', patient_id).stream()
        # inspection_notes = [doc.to_dict() for doc in inspection_docs]

        patient_data_list.append({
            'patient_data': patient_data,
            'mews_data': mews_data,
        })

    return {'patients': patient_data_list}

@router.post('/set_inspection_time/') 
async def time_set(inspection_time: InspectionsNote, user_data=Depends(verify_firebase_token)):  
    db = get_firestore_db()

    inspection_note = inspection_time.model_dump()
    received_time = inspection_note["time"]

    # Debug: Print received time before conversion
    print(f"🔥 Received Raw Time: {received_time} (Type: {type(received_time)})")

    # Convert string to datetime if needed
    if isinstance(received_time, str):
        received_time = datetime.fromisoformat(received_time)  

    # # Ensure it's in UTC without converting again
    # if received_time.tzinfo is None:
    #     received_time = received_time.replace(tzinfo=pytz.UTC)

    # Check if the received time is naive and assign UTC+7 (Bangkok timezone)
    if received_time.tzinfo is None:
        bangkok_tz = pytz.timezone("Asia/Bangkok")
        received_time = bangkok_tz.localize(received_time)  # Set timezone to UTC+7 (Bangkok time)

    # Debug: Print time after conversion
    print(f"✅ Storing in Firestore: {received_time} (Timezone: {received_time.tzinfo})")

    # # Force UTC to avoid timezone shifts
    # inspection_note["time"] = received_time.astimezone(pytz.UTC)

    # Force UTC+7 timezone for saving in Firestore
    inspection_note["time"] = received_time.astimezone(pytz.timezone("Asia/Bangkok"))


    # Debug: Print time after processing
    print(f"✅ Storing in Firestore: {inspection_note['time']} (UTC: {inspection_note['time'].utcoffset()})")

    # 🔹 Keep Your Original Firestore Logic 🔹
    doc_ref = db.collection("inspection_notes").add(inspection_note)
    mew_ref = db.collection("mews").add({
        "blood_pressure": "-",
        "consciousness": "-",
        "cvp": "-",
        "heart_rate": "-",
        "mews": "-",
        "patient_id": inspection_time.patient_id,
        "respiratory_rate": "-",
        "spo2": "-",
        "temperature": "-",
        "urine": "-",
        "is_assessed": False
    })

    
    note_ref = db.collection("inspection_notes").document(doc_ref[1].id)
    note_ref.update({"mews_id": mew_ref[1].id})

    note_ref.update({
        "audit_by": inspection_time.audit_by,
        "text": "-",
    })


    return {"message": "inspection_notes added successfully", "inspection_notes_id": doc_ref[1].id}

@router.post('/add_mews/{inspection_id}')
async def add_mews(mews_data: MEWSHandling, inspection_id: str, user_data=Depends(verify_firebase_token)):
    db = get_firestore_db()

    # Ensure inspection document exists
    note_ref = db.collection("inspection_notes").document(inspection_id)
    note_doc = note_ref.get()
    
    if not note_doc.exists:
        return {"error": "Inspection note not found"}, 404

    # Get existing MEWS document ID from inspection_notes
    mews_id = note_doc.to_dict().get("mews_id")

    # Ensure all strings in MEWS data are UTF-8 safe
    utf8_mews_data = ensure_utf8(mews_data.model_dump())

    local_tz = timezone(timedelta(hours=7))
    local_time = mews_data.assessed_time.replace(tzinfo=local_tz)
    utc_time = local_time.astimezone(timezone.utc)

    if mews_id:
        # Update existing MEWS document
        mew_ref = db.collection("mews").document(mews_id)
        mew_ref.update(utf8_mews_data)
        note_ref.update({"time": utc_time})
        print(f'johnL {utc_time}')
    else:
        # Create a new MEWS document and update the inspection note
        new_mew_ref = db.collection("mews").add(utf8_mews_data)
        mews_id = new_mew_ref.id
        note_ref.update({"mews_id": mews_id, "time": utc_time})
        
    return {"message": "MEWS data updated successfully", "mews_id": mews_id}

@router.post('/add_notes/{note_id}')
async def add_notes(note_id: str, note: NoteRequest, user_data=Depends(verify_firebase_token)): #✅
    db = get_firestore_db()

    # Define the collection and document path using the note_id
    doc_ref = db.collection('inspection_notes').document(note_id)
    
    # Prepare the data to be updated, including only the 'text' and 'time' fields
    note_data = {
        "text": note.text,
        "audit_by": note.audit_by,
    }
    
    # Update the document with the new data (leaves other fields unchanged)
    doc_ref.update(note_data)
    
    return {"message": "Note updated successfully", "note_id": note_id}
    
@router.post("/set_notification")
async def set_notification(schedule: NotificationSchedule, user_data=Depends(verify_firebase_token)):
    db = get_firestore_db()
    user_ref = db.collection("notifications").document(schedule.user_id)

    # Convert string to Firestore timestamp
    notification_time = datetime.fromisoformat(schedule.notification_time)

    user_ref.set({"notification_time": notification_time})

    return {"message": "Notification time set successfully"}