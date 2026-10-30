import asyncio
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from pymongo import AsyncMongoClient
from app.core.config import settings
from app.core.security import get_password_hash


async def seed_database():
    print(f"Connecting to MongoDB at {settings.MONGO_URI}...")
    client = AsyncMongoClient(settings.MONGO_URI)
    db = client[settings.DB_NAME]

    print("Cleaning existing collections...")
    await db.users.delete_many({})
    await db.patients.delete_many({})
    await db.appointments.delete_many({})
    await db.treatments.delete_many({})
    await db.xrays.delete_many({})
    await db.audit_logs.delete_many({})

    now = datetime.now(timezone.utc)
    clinic_id = "CLINIC-MAIN"

    print("Seeding Users...")
    admin_id = ObjectId()
    dentist_id = ObjectId()
    receptionist_id = ObjectId()

    users = [
        {
            "_id": admin_id,
            "name": "Dr. Sarah Admin",
            "email": "admin@dentcare.com",
            "password": get_password_hash("Admin@123456"),
            "role": "admin",
            "phone": "+1 (555) 100-2000",
            "specialization": "Clinical Director",
            "avatar": "default-avatar.png",
            "isActive": True,
            "clinicId": clinic_id,
            "createdAt": now,
            "updatedAt": now
        },
        {
            "_id": dentist_id,
            "name": "Dr. Marcus Vance",
            "email": "dentist@dentcare.com",
            "password": get_password_hash("Dentist@123456"),
            "role": "dentist",
            "phone": "+1 (555) 100-2001",
            "specialization": "Endodontics & Restorative",
            "avatar": "default-avatar.png",
            "isActive": True,
            "clinicId": clinic_id,
            "createdAt": now,
            "updatedAt": now
        },
        {
            "_id": receptionist_id,
            "name": "Emily Watson",
            "email": "receptionist@dentcare.com",
            "password": get_password_hash("Receptionist@123456"),
            "role": "receptionist",
            "phone": "+1 (555) 100-2002",
            "specialization": "Front Desk Coordinator",
            "avatar": "default-avatar.png",
            "isActive": True,
            "clinicId": clinic_id,
            "createdAt": now,
            "updatedAt": now
        }
    ]
    await db.users.insert_many(users)

    print("Seeding Patients...")
    p1_id = ObjectId()
    p2_id = ObjectId()
    patients = [
        {
            "_id": p1_id,
            "firstName": "John",
            "lastName": "Doe",
            "name": "John Doe",
            "patientNumber": "PT-20261030-0001",
            "patientId": "PT-20261030-0001",
            "email": "john.doe@example.com",
            "phone": "+1 (555) 234-5678",
            "dateOfBirth": "1988-04-12",
            "gender": "male",
            "address": {
                "street": "123 Elm Street",
                "city": "Metropolis",
                "state": "NY",
                "zipCode": "10001"
            },
            "bloodGroup": "O+",
            "allergies": ["Penicillin"],
            "medicalHistory": "Mild hypertension controlled by lisinopril.",
            "emergencyContact": {
                "name": "Jane Doe",
                "phone": "+1 (555) 987-6543",
                "relation": "Spouse"
            },
            "registeredBy": receptionist_id,
            "assignedDentist": dentist_id,
            "clinicId": clinic_id,
            "status": "active",
            "createdAt": now,
            "updatedAt": now
        },
        {
            "_id": p2_id,
            "firstName": "Alice",
            "lastName": "Smith",
            "name": "Alice Smith",
            "patientNumber": "PT-20261030-0002",
            "patientId": "PT-20261030-0002",
            "email": "alice.smith@example.com",
            "phone": "+1 (555) 345-6789",
            "dateOfBirth": "1995-09-23",
            "gender": "female",
            "address": {
                "street": "456 Oak Avenue",
                "city": "Metropolis",
                "state": "NY",
                "zipCode": "10002"
            },
            "bloodGroup": "A+",
            "allergies": [],
            "medicalHistory": "No prior medical conditions.",
            "emergencyContact": {
                "name": "Bob Smith",
                "phone": "+1 (555) 876-5432",
                "relation": "Brother"
            },
            "registeredBy": receptionist_id,
            "assignedDentist": dentist_id,
            "clinicId": clinic_id,
            "status": "active",
            "createdAt": now,
            "updatedAt": now
        }
    ]
    await db.patients.insert_many(patients)

    print("Seeding Appointments...")
    tomorrow = now + timedelta(days=1)
    appointments = [
        {
            "patient": p1_id,
            "patientId": p1_id,
            "dentist": dentist_id,
            "dentistId": dentist_id,
            "date": now,
            "startTime": "09:00",
            "endTime": "09:30",
            "duration": 30,
            "type": "cleaning",
            "status": "confirmed",
            "notes": "Routine biannual prophylaxis.",
            "createdBy": receptionist_id,
            "clinicId": clinic_id,
            "createdAt": now,
            "updatedAt": now
        },
        {
            "patient": p2_id,
            "patientId": p2_id,
            "dentist": dentist_id,
            "dentistId": dentist_id,
            "date": tomorrow,
            "startTime": "10:00",
            "endTime": "10:45",
            "duration": 45,
            "type": "filling",
            "status": "scheduled",
            "notes": "Tooth #14 occlusal composite restoration.",
            "createdBy": receptionist_id,
            "clinicId": clinic_id,
            "createdAt": now,
            "updatedAt": now
        }
    ]
    await db.appointments.insert_many(appointments)

    print("Seeding Treatments...")
    treatments = [
        {
            "patient": p1_id,
            "patientId": p1_id,
            "dentist": dentist_id,
            "dentistId": dentist_id,
            "treatmentType": "Prophylaxis",
            "procedure": "Full mouth ultrasonic scaling and polishing",
            "description": "Removed supra-gingival calculus. Gingival tissue healthy.",
            "diagnosis": "Generalized mild gingivitis",
            "teethNumbers": [14, 15, 30, 31],
            "teeth": [
                {"toothNumber": 14, "condition": "Cleaned", "surface": "Occlusal"},
                {"toothNumber": 30, "condition": "Cleaned", "surface": "Occlusal"}
            ],
            "medications": [
                {"name": "Chlorhexidine 0.12%", "dosage": "15ml rinse twice daily", "duration": "7 days"}
            ],
            "cost": 150.0,
            "status": "completed",
            "notes": "Patient advised on interdental flossing.",
            "clinicId": clinic_id,
            "createdAt": now - timedelta(days=14),
            "updatedAt": now - timedelta(days=14)
        }
    ]
    await db.treatments.insert_many(treatments)

    print("Database seeding completed successfully!")
    await client.close()


if __name__ == "__main__":
    asyncio.run(seed_database())
