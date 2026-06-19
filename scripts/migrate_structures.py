import shutil
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from database import db
from models import HealthFacility, MedicalRecord, Patient, ShareRequest, User


def rebuild_legacy_sqlite_tables(db_path):
    """Supprime les anciennes colonnes textuelles incompatibles avec les nouveaux modèles."""
    backup_path = db_path.with_suffix(".backup_before_structure_migration" + db_path.suffix)
    shutil.copy2(db_path, backup_path)

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=OFF")

    for table in ["patients_new", "medical_records_new", "share_requests_new"]:
        conn.execute(f"DROP TABLE IF EXISTS {table}")

    conn.execute(
        "CREATE TABLE patients_new (id INTEGER PRIMARY KEY, first_name VARCHAR(100) NOT NULL, last_name VARCHAR(100) NOT NULL, national_id VARCHAR(100) NOT NULL, sex VARCHAR(20) NOT NULL, date_of_birth DATE, phone VARCHAR(50), address TEXT, health_facility_id INTEGER NOT NULL, created_by_id INTEGER NOT NULL, created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)"
    )
    conn.execute(
        "INSERT INTO patients_new (id, first_name, last_name, national_id, sex, date_of_birth, phone, address, health_facility_id, created_by_id, created_at, updated_at) SELECT id, first_name, last_name, national_id, sex, date_of_birth, phone, address, health_facility_id, created_by_id, created_at, updated_at FROM patients"
    )
    conn.execute("DROP TABLE patients")
    conn.execute("ALTER TABLE patients_new RENAME TO patients")

    conn.execute(
        "CREATE TABLE medical_records_new (id INTEGER PRIMARY KEY, patient_id INTEGER NOT NULL, title VARCHAR(200) NOT NULL, summary TEXT NOT NULL, health_facility_id INTEGER NOT NULL, created_by_id INTEGER NOT NULL, created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)"
    )
    conn.execute(
        "INSERT INTO medical_records_new (id, patient_id, title, summary, health_facility_id, created_by_id, created_at, updated_at) SELECT id, patient_id, title, summary, health_facility_id, created_by_id, created_at, updated_at FROM medical_records"
    )
    conn.execute("DROP TABLE medical_records")
    conn.execute("ALTER TABLE medical_records_new RENAME TO medical_records")

    conn.execute(
        "CREATE TABLE share_requests_new (id INTEGER PRIMARY KEY, medical_record_id INTEGER NOT NULL, from_user_id INTEGER NOT NULL, to_user_id INTEGER, requested_by_id INTEGER NOT NULL, approved_by_id INTEGER, from_facility_id INTEGER NOT NULL, to_facility_id INTEGER NOT NULL, reason TEXT, status VARCHAR(20) NOT NULL, created_at DATETIME NOT NULL, accepted_at DATETIME, revoked_at DATETIME, expires_at DATETIME NOT NULL)"
    )
    conn.execute(
        "INSERT INTO share_requests_new (id, medical_record_id, from_user_id, to_user_id, requested_by_id, approved_by_id, from_facility_id, to_facility_id, reason, status, created_at, accepted_at, revoked_at, expires_at) SELECT id, medical_record_id, from_user_id, to_user_id, from_user_id, NULL, from_facility_id, to_facility_id, reason, status, created_at, accepted_at, revoked_at, datetime(created_at, '+7 days') FROM share_requests"
    )
    conn.execute("DROP TABLE share_requests")
    conn.execute("ALTER TABLE share_requests_new RENAME TO share_requests")

    conn.execute("PRAGMA foreign_keys=ON")
    conn.commit()
    conn.close()


def get_or_create_facility(name):
    """Récupère ou crée une structure de santé."""
    facility_name = (name or "Structure non renseignée").strip() or "Structure non renseignée"
    facility = HealthFacility.query.filter_by(name=facility_name).first()
    if facility:
        return facility

    facility = HealthFacility(name=facility_name, facility_type="centre_medical")
    db.session.add(facility)
    db.session.commit()
    return facility


def fill_facility_links():
    """Remplit les liens manquants vers health_facilities."""
    for user in User.query.all():
        if not user.health_facility_id:
            user.health_facility_id = get_or_create_facility("Structure non renseignée").id

    for patient in Patient.query.all():
        if not patient.health_facility_id:
            patient.health_facility_id = patient.created_by.health_facility_id

    for record in MedicalRecord.query.all():
        if not record.health_facility_id:
            record.health_facility_id = record.patient.health_facility_id

    for share in ShareRequest.query.all():
        if not share.requested_by_id:
            share.requested_by_id = share.from_user_id
        if not share.expires_at:
            share.expires_at = share.created_at

    db.session.commit()


def main():
    """Lance la migration complète vers les structures de santé."""
    db_path = PROJECT_ROOT / "database" / "medical_platform.db"

    if db_path.exists():
        rebuild_legacy_sqlite_tables(db_path)

    app = create_app()

    with app.app_context():
        db.create_all()
        fill_facility_links()

    print("Migration vers health_facilities terminée avec succès.")
    print(f"Structures : {HealthFacility.query.count()}")
    print(f"Utilisateurs : {User.query.count()}")
    print(f"Patients : {Patient.query.count()}")
    print(f"Dossiers médicaux : {MedicalRecord.query.count()}")
    print(f"Demandes de partage : {ShareRequest.query.count()}")


if __name__ == "__main__":
    main()
