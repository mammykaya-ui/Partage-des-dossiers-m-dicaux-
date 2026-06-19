from datetime import datetime, timezone

from database import db


class HealthFacility(db.Model):
    """Structure de santé : hôpital, clinique ou centre médical."""

    __tablename__ = "health_facilities"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), unique=True, nullable=False, index=True)
    facility_type = db.Column(db.String(100), nullable=False, default="centre_medical")
    address = db.Column(db.Text, nullable=True)
    phone = db.Column(db.String(50), nullable=True)
    email = db.Column(db.String(255), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def get_label(self):
        """Retourne le libellé complet de la structure."""
        return f"{self.name} ({self.facility_type})"

    def __repr__(self):
        """Représentation lisible de la structure pour le débogage."""
        return f"<HealthFacility {self.name}>"
