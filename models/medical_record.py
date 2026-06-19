from datetime import datetime, timezone

from database import db


class MedicalRecord(db.Model):
    """Dossier médical rattaché à un patient et à une structure de santé."""

    __tablename__ = "medical_records"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    summary = db.Column(db.Text, nullable=False)
    health_facility_id = db.Column(db.Integer, db.ForeignKey("health_facilities.id"), nullable=False, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relations avec le patient, la structure, le créateur et les éléments médicaux.
    patient = db.relationship("Patient", backref="medical_records")
    health_facility = db.relationship("HealthFacility", backref="medical_records")
    created_by = db.relationship("User", backref="medical_records")
    consultations = db.relationship("Consultation", backref="medical_record", cascade="all, delete-orphan")
    diagnoses = db.relationship("Diagnosis", backref="medical_record", cascade="all, delete-orphan")
    treatments = db.relationship("Treatment", backref="medical_record", cascade="all, delete-orphan")

    def __repr__(self):
        """Représentation lisible du dossier médical pour le débogage."""
        return f"<MedicalRecord {self.title}>"


class Consultation(db.Model):
    """Consultation médicale ajoutée dans un dossier."""

    __tablename__ = "consultations"

    id = db.Column(db.Integer, primary_key=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey("medical_records.id"), nullable=False, index=True)
    consultation_date = db.Column(db.DateTime(timezone=True), nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    created_by = db.relationship("User", backref="consultations")

    def __repr__(self):
        """Représentation lisible de la consultation pour le débogage."""
        return f"<Consultation {self.id}>"


class Diagnosis(db.Model):
    """Diagnostic médical associé à un dossier."""

    __tablename__ = "diagnoses"

    id = db.Column(db.Integer, primary_key=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey("medical_records.id"), nullable=False, index=True)
    code = db.Column(db.String(50), nullable=True)
    description = db.Column(db.Text, nullable=False)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    created_by = db.relationship("User", backref="diagnoses")

    def __repr__(self):
        """Représentation lisible du diagnostic pour le débogage."""
        return f"<Diagnosis {self.id}>"


class Treatment(db.Model):
    """Traitement prescrit dans un dossier médical."""

    __tablename__ = "treatments"

    id = db.Column(db.Integer, primary_key=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey("medical_records.id"), nullable=False, index=True)
    medication = db.Column(db.String(255), nullable=False)
    dosage = db.Column(db.String(255), nullable=False)
    duration = db.Column(db.String(255), nullable=True)
    instructions = db.Column(db.Text, nullable=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    created_by = db.relationship("User", backref="treatments")

    def __repr__(self):
        """Représentation lisible du traitement pour le débogage."""
        return f"<Treatment {self.medication}>"
