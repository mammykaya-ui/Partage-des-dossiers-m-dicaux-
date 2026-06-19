from datetime import datetime, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from database import db
from models import AccessLog, MedicalRecord, Notification, Patient, ShareRequest, User


# Blueprint dédié au partage sécurisé des dossiers médicaux.
sharing_bp = Blueprint("sharing", __name__, url_prefix="/sharing")


def _get_record_or_404(record_id):
    """Récupère un dossier médical ou retourne une erreur 404."""
    return MedicalRecord.query.get_or_404(record_id)


def _can_manage_record(record):
    """Vérifie si l'utilisateur actuel peut gérer le dossier médical."""
    patient = Patient.query.get(record.patient_id)

    if patient and patient.health_facility_id == current_user.health_facility_id:
        return True

    return record.created_by_id == current_user.id


def _get_share_or_404(share_id):
    """Récupère une demande de partage ou retourne une erreur 404."""
    return ShareRequest.query.get_or_404(share_id)


def _notify_facility(facility_id, title, message, share_request=None):
    """Crée une notification interne pour tous les utilisateurs d'une structure."""
    users = User.query.filter_by(health_facility_id=facility_id).all()

    for user in users:
        notification = Notification(
            recipient_user_id=user.id,
            facility_id=facility_id,
            share_request_id=share_request.id if share_request else None,
            title=title,
            message=message,
        )
        db.session.add(notification)


def _create_share_request(record, target_user, reason):
    """Crée une demande de partage et notifie la structure cible."""
    existing_share = ShareRequest.query.filter_by(
        medical_record_id=record.id,
        to_facility_id=target_user.health_facility_id,
    ).filter(ShareRequest.revoked_at.is_(None)).filter(
        ShareRequest.status.in_(["pending", "accepted"])
    ).first()

    if existing_share:
        return existing_share, False

    share = ShareRequest(
        medical_record_id=record.id,
        from_user_id=current_user.id,
        to_user_id=target_user.id,
        requested_by_id=current_user.id,
        from_facility_id=current_user.health_facility_id,
        to_facility_id=target_user.health_facility_id,
        reason=reason or None,
    )

    db.session.add(share)
    db.session.flush()

    _notify_facility(
        target_user.health_facility_id,
        "Nouvelle demande d'accès médical",
        f"{current_user.get_full_name()} demande l'accès au dossier « {record.title} ».",
        share,
    )

    AccessLog.record_access(record, current_user, "access_requested", request)

    return share, True


@sharing_bp.route("/records/<int:record_id>/share", methods=["GET", "POST"])
@login_required
def share_record(record_id):
    """Demande le partage d'un dossier médical vers une autre structure."""
    record = _get_record_or_404(record_id)

    if not _can_manage_record(record):
        abort(403)

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        reason = request.form.get("reason", "").strip()
        target_user = User.query.filter_by(email=email).first()

        if not target_user:
            flash("Aucun utilisateur ne correspond à cette adresse email.", "danger")
            return render_template("sharing/share_form.html", record=record)

        if target_user.health_facility_id == current_user.health_facility_id:
            flash("Cet utilisateur appartient déjà à votre structure.", "warning")
            return render_template("sharing/share_form.html", record=record)

        share, created = _create_share_request(record, target_user, reason)

        if not created:
            flash("Une demande de partage existe déjà pour cette structure.", "warning")
        else:
            flash("Demande de partage envoyée avec succès.", "success")

        return redirect(url_for("sharing.sent_requests"))

    return render_template("sharing/share_form.html", record=record)


@sharing_bp.route("/requests/patient/<int:patient_id>", methods=["POST"])
@login_required
def request_patient_access(patient_id):
    """Demande l'accès aux dossiers médicaux d'un patient externe."""
    patient = Patient.query.get_or_404(patient_id)

    if patient.health_facility_id == current_user.health_facility_id:
        flash("Ce patient appartient déjà à votre structure.", "warning")
        return redirect(url_for("patients.detail", patient_id=patient.id))

    records = MedicalRecord.query.filter_by(patient_id=patient.id).all()

    if not records:
        flash("Aucun dossier médical n'est disponible pour ce patient.", "info")
        return redirect(url_for("patients.search"))

    target_user = User.query.filter_by(health_facility_id=patient.health_facility_id).first()

    if not target_user:
        flash("Aucun utilisateur n'est rattaché à la structure propriétaire.", "danger")
        return redirect(url_for("patients.search"))

    reason = request.form.get("reason", "").strip()
    created_count = 0
    existing_count = 0

    for record in records:
        share, created = _create_share_request(record, target_user, reason)
        if created:
            created_count += 1
        else:
            existing_count += 1

    db.session.commit()

    if created_count:
        flash(f"{created_count} demande(s) d'accès envoyée(s).", "success")
    if existing_count:
        flash(f"{existing_count} demande(s) existai(en)t déjà.", "warning")

    return redirect(url_for("patients.search"))


@sharing_bp.route("/requests/facility/<int:patient_id>/<int:facility_id>", methods=["POST"])
@login_required
def request_facility_access(patient_id, facility_id):
    """Demande l'accès aux dossiers d'un patient dans un hôpital précis."""
    patient = Patient.query.get_or_404(patient_id)

    if patient.health_facility_id == current_user.health_facility_id:
        flash("Ce patient appartient déjà à votre structure.", "warning")
        return redirect(url_for("patients.detail", patient_id=patient.id))

    records = MedicalRecord.query.filter_by(
        patient_id=patient.id,
        health_facility_id=facility_id,
    ).all()

    if not records:
        flash("Aucun dossier médical trouvé dans cet hôpital pour ce patient.", "info")
        return redirect(url_for("patients.search"))

    target_user = User.query.filter_by(health_facility_id=facility_id).first()

    if not target_user:
        flash("Aucun médecin ou personnel n'est rattaché à cet hôpital.", "danger")
        return redirect(url_for("patients.search"))

    reason = request.form.get("reason", "").strip()
    created_count = 0
    existing_count = 0

    for record in records:
        share, created = _create_share_request(record, target_user, reason)
        if created:
            created_count += 1
        else:
            existing_count += 1

    db.session.commit()

    if created_count:
        flash(f"{created_count} demande(s) envoyée(s) à l'hôpital.", "success")
    if existing_count:
        flash(f"{existing_count} demande(s) existai(en)t déjà.", "warning")

    return redirect(url_for("patients.search"))


@sharing_bp.route("/sent")
@login_required
def sent_requests():
    """Liste les demandes de partage envoyées par la structure de l'utilisateur."""
    share_requests = ShareRequest.query.filter_by(
        from_facility_id=current_user.health_facility_id
    ).order_by(ShareRequest.created_at.desc()).all()

    return render_template("sharing/sent.html", share_requests=share_requests)


@sharing_bp.route("/received")
@login_required
def received_requests():
    """Liste les demandes de partage reçues par la structure de l'utilisateur."""
    share_requests = ShareRequest.query.filter_by(
        to_facility_id=current_user.health_facility_id
    ).order_by(ShareRequest.created_at.desc()).all()

    return render_template("sharing/received.html", share_requests=share_requests)


@sharing_bp.route("/requests/<int:share_id>/accept", methods=["POST"])
@login_required
def accept_request(share_id):
    """Accepte une demande de partage reçue."""
    share = _get_share_or_404(share_id)

    if share.to_facility_id != current_user.health_facility_id:
        abort(403)

    if share.status != "pending":
        flash("Cette demande de partage ne peut plus être acceptée.", "warning")
        return redirect(url_for("sharing.received_requests"))

    share.status = "accepted"
    share.accepted_at = datetime.now(timezone.utc)
    share.approved_by_id = current_user.id
    db.session.commit()

    AccessLog.record_access(share.medical_record, current_user, "access_granted", request)

    _notify_facility(
        share.from_facility_id,
        "Demande d'accès acceptée",
        f"Votre demande pour le dossier « {share.medical_record.title} » a été acceptée.",
        share,
    )

    flash("Demande de partage acceptée.", "success")
    return redirect(url_for("sharing.received_requests"))


@sharing_bp.route("/requests/<int:share_id>/reject", methods=["POST"])
@login_required
def reject_request(share_id):
    """Refuse une demande de partage reçue."""
    share = _get_share_or_404(share_id)

    if share.to_facility_id != current_user.health_facility_id:
        abort(403)

    if share.status != "pending":
        flash("Cette demande de partage ne peut plus être refusée.", "warning")
        return redirect(url_for("sharing.received_requests"))

    share.status = "rejected"
    db.session.commit()

    AccessLog.record_access(share.medical_record, current_user, "access_denied", request)

    _notify_facility(
        share.from_facility_id,
        "Demande d'accès refusée",
        f"Votre demande pour le dossier « {share.medical_record.title} » a été refusée.",
        share,
    )

    flash("Demande de partage refusée.", "info")
    return redirect(url_for("sharing.received_requests"))


@sharing_bp.route("/requests/<int:share_id>/revoke", methods=["POST"])
@login_required
def revoke_request(share_id):
    """Révoque un partage déjà accepté."""
    share = _get_share_or_404(share_id)

    if share.from_facility_id != current_user.health_facility_id:
        abort(403)

    if share.status != "accepted":
        flash("Seul un partage accepté peut être révoqué.", "warning")
        return redirect(url_for("sharing.sent_requests"))

    share.status = "revoked"
    share.revoked_at = datetime.now(timezone.utc)
    db.session.commit()

    AccessLog.record_access(share.medical_record, current_user, "access_revoked", request)

    _notify_facility(
        share.to_facility_id,
        "Accès révoqué",
        f"L'accès au dossier « {share.medical_record.title} » a été révoqué.",
        share,
    )

    flash("Partage révoqué avec succès.", "success")
    return redirect(url_for("sharing.sent_requests"))


@sharing_bp.route("/shared")
@login_required
def shared_records():
    """Liste les dossiers médicaux partagés avec la structure de l'utilisateur."""
    shares = ShareRequest.query.filter_by(
        to_facility_id=current_user.health_facility_id,
        status="accepted",
    ).filter(ShareRequest.revoked_at.is_(None)).order_by(
        ShareRequest.accepted_at.desc()
    ).all()

    return render_template("sharing/shared.html", shares=shares)


@sharing_bp.route("/records/<int:record_id>/accesses")
@login_required
def access_history(record_id):
    """Affiche l'historique des accès à un dossier médical."""
    record = _get_record_or_404(record_id)

    if not _can_manage_record(record):
        abort(403)

    logs = AccessLog.query.filter_by(medical_record_id=record.id).order_by(
        AccessLog.accessed_at.desc()
    ).all()

    return render_template("sharing/access_history.html", record=record, logs=logs)
