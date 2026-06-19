from datetime import datetime, timedelta, timezone

from database import db


class ShareRequest(db.Model):
    """Demande de partage d'un dossier médical entre deux structures de santé."""

    __tablename__ = "share_requests"

    id = db.Column(db.Integer, primary_key=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey("medical_records.id"), nullable=False, index=True)
    from_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    to_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    requested_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    approved_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    from_facility_id = db.Column(db.Integer, db.ForeignKey("health_facilities.id"), nullable=False, index=True)
    to_facility_id = db.Column(db.Integer, db.ForeignKey("health_facilities.id"), nullable=False, index=True)
    reason = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    accepted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    revoked_at = db.Column(db.DateTime(timezone=True), nullable=True)
    expires_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc) + timedelta(days=7),
    )

    medical_record = db.relationship("MedicalRecord", backref="share_requests")
    from_user = db.relationship("User", foreign_keys=[from_user_id], backref="sent_share_requests")
    to_user = db.relationship("User", foreign_keys=[to_user_id], backref="received_share_requests")
    requested_by = db.relationship("User", foreign_keys=[requested_by_id], backref="requested_share_requests")
    approved_by = db.relationship("User", foreign_keys=[approved_by_id], backref="approved_share_requests")
    from_facility = db.relationship("HealthFacility", foreign_keys=[from_facility_id], backref="sent_share_requests")
    to_facility = db.relationship("HealthFacility", foreign_keys=[to_facility_id], backref="received_share_requests")

    def is_active(self):
        """Indique si la demande est encore valide."""
        return self.status == "accepted" and self.revoked_at is None and self.expires_at > datetime.now(timezone.utc)


class AccessLog(db.Model):
    """Journal d'audit qui trace chaque accès à un dossier médical."""

    __tablename__ = "access_logs"

    id = db.Column(db.Integer, primary_key=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey("medical_records.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    facility_id = db.Column(db.Integer, db.ForeignKey("health_facilities.id"), nullable=False, index=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    ip_address = db.Column(db.String(100), nullable=True)
    user_agent = db.Column(db.Text, nullable=True)
    accessed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    medical_record = db.relationship("MedicalRecord", backref="access_logs")
    user = db.relationship("User", backref="access_logs")
    facility = db.relationship("HealthFacility", backref="access_logs")

    @staticmethod
    def record_access(record, user, action, flask_request=None):
        """Enregistre une action d'accès dans l'historique d'audit."""
        ip_address = None
        user_agent = None

        if flask_request:
            ip_address = flask_request.remote_addr
            user_agent = flask_request.headers.get("User-Agent")

        log = AccessLog(
            medical_record_id=record.id,
            user_id=user.id,
            facility_id=user.health_facility_id,
            action=action,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        db.session.add(log)
        db.session.commit()

        return log
