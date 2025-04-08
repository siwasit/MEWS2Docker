from fastapi import APIRouter, HTTPException, Depends, Header
from fastapi.responses import JSONResponse
from app.firebase_db import get_firestore_db
from app.model import PatientData, PatientUserLinks
from datetime import datetime
import pytz

router = APIRouter()

def make_serializable(obj):
    if isinstance(obj, dict):
        return {k: make_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [make_serializable(item) for item in obj]
    elif isinstance(obj, datetime):
        # Convert datetime to string in readable format
        return obj.strftime('%Y-%m-%d %H:%M:%S')
    else:
        return obj

@router.get("/")
def get_patients():  # ✅ 
    # Retrieve user from Firestore
    db = get_firestore_db()  # Get Firestore DB client
    patients_ref = db.collection('patients')
    patients = patients_ref.stream()

    all_patients = []

    for patient in patients:
        patient_data = patient.to_dict()  # Convert document to dictionary
        patient_data['patient_id'] = patient.id  # Include document ID if needed
        all_patients.append(patient_data)

    return {"patients": all_patients}

# @router.get("/report/{patient_id}")
# def get_report(patient_id: str):  #✅ 
#     db = get_firestore_db()

#     # Fetch patient data from 'patients' collection
#     patient_ref = db.collection('patients').document(patient_id)
#     patient_doc = patient_ref.get()

#     if not patient_doc.exists:
#         raise HTTPException(status_code=404, detail="Patient not found")

#     patient_data = patient_doc.to_dict()

#     # Fetch related reports from 'mews' collection
#     mews_ref = db.collection('mews').where("patient_id", "==", patient_id)
#     mews_docs = mews_ref.stream()

#     # Fetch related reports from 'inspection_notes' collection
#     note_ref = db.collection('inspection_notes').where("patient_id", "==", patient_id)
#     note_docs = note_ref.stream()

#     # Convert mews documents into a list
#     mews_reports = [{"mews_id": doc.id, **doc.to_dict()} for doc in mews_docs]

#     # Convert note documents into a dictionary where mews_id is the key
#     note_reports = [
#         {**doc.to_dict(), "report_id": doc.id}  # Add report_id (the document ID)
#         for doc in note_docs
#     ]
    
#     # Convert note_reports into a dictionary where mews_id is the key
#     note_dict = {note["mews_id"]: note for note in note_reports if "mews_id" in note}

#     # Merge mews_reports with corresponding note_reports based on mews_id
#     full_reports = [
#         {**mews, **note_dict.get(mews["mews_id"], {})} for mews in mews_reports
#     ]

#     print(full_reports[0].get('time'))

#     return {
#         "patient_id": patient_id,
#         "patient_info": patient_data,
#         "full_reports": full_reports,
#     }

def ensure_utf8(data):
    if isinstance(data, dict):
        return {k: ensure_utf8(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [ensure_utf8(item) for item in data]
    elif isinstance(data, str):
        # Ensure UTF-8 encoding and then decode
        return data.encode("utf-8", errors="replace").decode("utf-8")
    else:
        return data

@router.get("/report/{patient_id}")
def get_report(patient_id: str):
    db = get_firestore_db()

    # Fetch patient data from 'patients' collection
    patient_ref = db.collection('patients').document(patient_id)
    patient_doc = patient_ref.get()

    if not patient_doc.exists:
        raise HTTPException(status_code=404, detail="Patient not found")

    patient_data = patient_doc.to_dict()

    # Fetch related reports from 'mews' collection
    mews_ref = db.collection('mews').where("patient_id", "==", patient_id)
    mews_docs = mews_ref.stream()

    # Fetch related reports from 'inspection_notes' collection
    note_ref = db.collection('inspection_notes').where("patient_id", "==", patient_id)
    note_docs = note_ref.stream()

    # Convert mews documents into a list
    mews_reports = [{"mews_id": doc.id, **doc.to_dict()} for doc in mews_docs]

    # Convert note documents into a list and add the report_id (document ID)
    note_reports = [
        {**doc.to_dict(), "report_id": doc.id}  # Add report_id (the document ID)
        for doc in note_docs
    ]
    
    # Convert note_reports into a dictionary where mews_id is the key
    note_dict = {note["mews_id"]: note for note in note_reports if "mews_id" in note}

    # Merge mews_reports with corresponding note_reports based on mews_id
    full_reports = [
        {**mews, **note_dict.get(mews["mews_id"], {})} for mews in mews_reports
    ]

    # Convert the 'time' field to UTC+7 for display
    bangkok_tz = pytz.timezone("Asia/Bangkok")

    for report in full_reports:
        if 'time' in report:
            time_value = report['time']
            if isinstance(time_value, str):
                time_value = datetime.fromisoformat(time_value)

            # Ensure the time is in UTC and convert to UTC+7 (Bangkok Time)
            if time_value.tzinfo is None:
                # If naive, assume it is in UTC
                time_value = pytz.utc.localize(time_value)
            
            # Convert to UTC+7 (Bangkok Time)
            report['time'] = time_value.astimezone(bangkok_tz).strftime('%Y-%m-%d %H:%M:%S')

    # Ensure all strings are UTF-8 safe
    patient_data = make_serializable(patient_data)
    full_reports = make_serializable(full_reports)

    return JSONResponse(
        content={
            "patient_id": patient_id,
            "patient_info": patient_data,
            "full_reports": full_reports,
        },
        headers={"Content-Type": "application/json; charset=utf-8"}
    )

@router.post("/add_patient/") 
async def add_patient(patient: PatientData): #✅
    db = get_firestore_db()

    utc_now = datetime.now(pytz.utc)
    patient_dict = patient.model_dump()
    patient_dict["created_at"] = utc_now # Ensure created_at is added

    # Add patient to Firestore
    doc_ref = db.collection("patients").add(patient_dict)

    return {"message": "Patient added successfully", "patient_id": doc_ref[1].id}

@router.get("/get_patient/{patient_id}")
async def get_patient_data(patient_id: str):  #✅
    db = get_firestore_db()
    
    patient_ref = db.collection("patients").document(patient_id)
    patient_doc = patient_ref.get()

    if not patient_doc.exists:
        raise HTTPException(status_code=404, detail="Patient not found")

    patient_data = patient_doc.to_dict()
    
    return {"patient_id": patient_id, "data": patient_data}

@router.put("/update_patient/{patient_id}") #must 'post' every attributes
async def update_patient_data(patient_id: str, patient: PatientData):  #✅
    db = get_firestore_db()
    
    # Get the reference to the existing patient document
    patient_ref = db.collection("patients").document(patient_id)
    
    # Check if the document exists
    patient_doc = patient_ref.get()
    if not patient_doc.exists:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Update the existing patient document with new data
    patient_ref.update(patient.model_dump())  # Use model_dump() to convert Pydantic model to dict
    
    return {"message": "Patient updated successfully", "patient_id": patient_id}

@router.get("/get-links-by-user/{user_id}")
async def get_links_by_user(user_id: str): #✅
    db = get_firestore_db()

    # Query to fetch documents where the "uid" field matches the provided uid
    links_ref = db.collection("patient_user_links").where("user_id", "==", user_id)

    # Fetch the documents as a stream
    links = links_ref.stream()

    all_links = []
    for link in links:
        all_links.append({"link_id": link.id, "data": link.to_dict()})

    if not all_links:
        raise HTTPException(status_code=404, detail="No links found for this user")

    return {"message": "Links retrieved successfully", "data": all_links}

@router.post("/take-in/")
async def take_in(patient_user_link: PatientUserLinks): #✅
    db = get_firestore_db()

    link_ref  = db.collection("patient_user_links").add(patient_user_link.model_dump())
    
    link_doc = link_ref[1].get()
    
    if link_doc.exists:
        link_data = link_doc.to_dict()  # Get the data of the document
    else:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return {"message": "Links established successfully", "data": link_data}

@router.delete("/delete-link/{link_id}")
async def delete_link(link_id: str): #✅
    db = get_firestore_db()

    # Get the reference to the document using the link_id
    link_ref = db.collection("patient_user_links").document(link_id)
    
    # Check if the document exists before attempting to delete it
    link_doc = link_ref.get()

    if link_doc.exists:
        # Delete the document
        link_ref.delete()
        return {"message": "Link deleted successfully"}
    else:
        raise HTTPException(status_code=404, detail="Link not found")
    
@router.delete("/delete-patient/{patient_id}")
async def delete_patient(patient_id: str):
    db = get_firestore_db()

    # Get patient reference
    patient_ref = db.collection("patients").document(patient_id)
    patient_doc = patient_ref.get()

    if not patient_doc.exists:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Get all inspection notes linked to the patient
    inspection_notes = db.collection("inspection_notes").where("patient_id", "==", patient_id).stream()
    # Track mews_ids to delete them later 
    mews_ids_to_delete = []

    for note in inspection_notes:
        note_data = note.to_dict()
        mews_id = note_data.get("mews_id")

        if mews_id:
            mews_ids_to_delete.append(mews_id)

        # Delete the inspection note document
        db.collection("inspection_notes").document(note.id).delete()

    # Delete all mews documents linked to the deleted notes
    for mews_id in mews_ids_to_delete:
        mews_ref = db.collection("mews").document(mews_id)
        if mews_ref.get().exists:
            mews_ref.delete()

    # Delete all patient-user link records linked to this patient
    patient_user_links = db.collection("patient_user_links").where("patient_id", "==", patient_id).stream()
    for link in patient_user_links:
        db.collection("patient_user_links").document(link.id).delete()

    # Delete the patient document
    patient_ref.delete()

    return {"message": "Patient and all related records deleted successfully"}
    
@router.get("/get-note/{mews_id}")
async def get_inspection_note(mews_id: str): #✅
    db = get_firestore_db()

    # Query to fetch the inspection note for the specified patient and inspection time
    inspection_ref = db.collection("inspection_notes") \
                        .where("mews_id", "==", mews_id) \
    
    # Fetch the documents as a stream
    inspection_notes = inspection_ref.stream()

    # Initialize a list to hold all found notes
    notes = []
    for note in inspection_notes:
        notes.append({"note_id": note.id, "data": note.to_dict()})

    if not notes:
        raise HTTPException(status_code=404, detail="No inspection note found for this patient and time")

    return {"message": "Inspection note retrieved successfully", "data": notes}
