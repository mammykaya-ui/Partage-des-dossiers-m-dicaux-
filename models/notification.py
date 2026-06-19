from datetime import datetime, timezone

from database import db


class Notification(db.Model):
    """Notification interne liée à une demande de partage."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    recipient_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    facility_id = db.Column(db.Integer, db.ForeignKey("health_facilities.id"), nullable=False, index=True)
    share_request_id = db.Column(db.Integer, db.ForeignKey("share_requests.id"), nullable=True, index=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    recipient = db.relationship("User", backref="notifications")
    facility = db.relationship("HealthFacility", backref="notifications")
    share_request = db.relationship("ShareRequest", backref="notifications")

    def __repr__(self):
        """Représentation lisible de la notification pour le débogage."""
        return f"<Notification {self.title}>"
