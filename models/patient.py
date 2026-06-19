from datetime import datetime, timezone

from database import db


class Patient(db.Model):
    """Modèle patient lié à une structure de santé et à l'utilisateur qui l'a créé."""

    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    national_id = db.Column(db.String(100), unique=True, nullable=False, index=True)
    sex = db.Column(db.String(20), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=True)
    phone = db.Column(db.String(50), nullable=True)
    address = db.Column(db.Text, nullable=True)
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

    # Relations avec la structure de santé et l'utilisateur créateur.
    health_facility = db.relationship("HealthFacility", backref="patients")
    created_by = db.relationship("User", backref="patients")

    def get_full_name(self):
        """Retourne le nom complet du patient."""
        return f"{self.first_name} {self.last_name}"

    def __repr__(self):
        """Représentation lisible du patient pour le débogage."""
        return f"<Patient {self.national_id}>"
