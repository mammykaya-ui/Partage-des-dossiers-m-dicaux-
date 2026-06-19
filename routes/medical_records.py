from datetime import datetime, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from database import db
from models import AccessLog, Consultation, Diagnosis, MedicalRecord, Patient, ShareRequest, Treatment


# Blueprint dédié aux dossiers médicaux des patients.
medical_records_bp = Blueprint("medical_records", __name__, url_prefix="/patients/<int:patient_id>/records")


def _get_patient_or_404(patient_id):
    """Récupère un patient ou retourne une erreur 404."""
    return Patient.query.get_or_404(patient_id)


def _can_access_patient(patient):
    """Vérifie si l'utilisateur actuel peut accéder au patient."""
    if patient.health_facility_id == current_user.health_facility_id:
        return True

    return patient.created_by_id == current_user.id


def _can_access_patient_records(patient):
    """Vérifie si l'utilisateur peut voir les dossiers d'un patient."""
    if _can_access_patient(patient):
        return True

    return ShareRequest.query.join(MedicalRecord).filter(
        MedicalRecord.patient_id == patient.id,
        ShareRequest.to_user_id == current_user.id,
        ShareRequest.status == "accepted",
        ShareRequest.revoked_at.is_(None),
    ).first() is not None


def _can_access_record(record):
    """Vérifie si l'utilisateur actuel peut accéder à un dossier médical."""
    if _can_access_patient(record.patient):
        return True

    return ShareRequest.query.filter_by(
        medical_record_id=record.id,
        to_user_id=current_user.id,
        status="accepted",
    ).filter(ShareRequest.revoked_at.is_(None)).first() is not None


def _get_record_or_404(patient_id, record_id):
    """Récupère un dossier médical rattaché au bon patient."""
    record = MedicalRecord.query.get_or_404(record_id)

    if record.patient_id != patient_id:
        abort(404)

    return record


def _parse_datetime(value):
    """Convertit une chaîne datetime-local au format attendu par SQLAlchemy."""
    if not value:
        return datetime.now(timezone.utc)

    return datetime.strptime(value, "%Y-%m-%dT%H:%M")


@medical_records_bp.route("/")
@login_required
def index(patient_id):
    """Liste les dossiers médicaux d'un patient."""
    patient = _get_patient_or_404(patient_id)

    if not _can_access_patient_records(patient):
        abort(403)

    records = MedicalRecord.query.filter_by(patient_id=patient.id).order_by(
        MedicalRecord.created_at.desc()
    ).all()

    return render_template("medical_records/index.html", patient=patient, records=records)


@medical_records_bp.route("/create", methods=["GET", "POST"])
@login_required
def create(patient_id):
    """Crée un nouveau dossier médical pour un patient."""
    patient = _get_patient_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        summary = request.form.get("summary", "").strip()

        if not all([title, summary]):
            flash("Le titre et le résumé sont obligatoires.", "danger")
            return render_template("medical_records/form.html", patient=patient, record=None)

        record = MedicalRecord(
            patient_id=patient.id,
            title=title,
            summary=summary,
            health_facility_id=current_user.health_facility_id,
            created_by_id=current_user.id,
        )

        db.session.add(record)
        db.session.commit()

        AccessLog.record_access(record, current_user, "record_created", request)

        flash("Dossier médical créé avec succès.", "success")
        return redirect(url_for("medical_records.detail", patient_id=patient.id, record_id=record.id))

    return render_template("medical_records/form.html", patient=patient, record=None)


@medical_records_bp.route("/<int:record_id>")
@login_required
def detail(patient_id, record_id):
    """Affiche un dossier médical avec ses consultations, diagnostics et traitements."""
    patient = _get_patient_or_404(patient_id)

    if not _can_access_record(MedicalRecord.query.get_or_404(record_id)):
        abort(403)

    record = _get_record_or_404(patient_id, record_id)

    AccessLog.record_access(record, current_user, "viewed", request)

    return render_template(
        "medical_records/detail.html",
        patient=patient,
        record=record,
    )


@medical_records_bp.route("/<int:record_id>/edit", methods=["GET", "POST"])
@login_required
def edit(patient_id, record_id):
    """Modifie un dossier médical existant."""
    patient = _get_patient_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    record = _get_record_or_404(patient_id, record_id)

    if request.method == "POST":
        record.title = request.form.get("title", "").strip()
        record.summary = request.form.get("summary", "").strip()
        record.health_facility_id = current_user.health_facility_id

        if not all([record.title, record.summary]):
            flash("Le titre et le résumé sont obligatoires.", "danger")
            return render_template("medical_records/form.html", patient=patient, record=record)

        db.session.commit()

        AccessLog.record_access(record, current_user, "record_updated", request)

        flash("Dossier médical modifié avec succès.", "success")
        return redirect(url_for("medical_records.detail", patient_id=patient.id, record_id=record.id))

    return render_template("medical_records/form.html", patient=patient, record=record)


@medical_records_bp.route("/<int:record_id>/consultation", methods=["GET", "POST"])
@login_required
def add_consultation(patient_id, record_id):
    """Ajoute une consultation dans un dossier médical."""
    patient = _get_patient_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    record = _get_record_or_404(patient_id, record_id)

    if request.method == "POST":
        consultation_date = _parse_datetime(request.form.get("consultation_date", ""))
        reason = request.form.get("reason", "").strip()
        notes = request.form.get("notes", "").strip()

        if not reason:
            flash("Le motif de consultation est obligatoire.", "danger")
            return render_template(
                "medical_records/consultation_form.html",
                patient=patient,
                record=record,
            )

        consultation = Consultation(
            medical_record_id=record.id,
            consultation_date=consultation_date,
            reason=reason,
            notes=notes,
            created_by_id=current_user.id,
        )

        db.session.add(consultation)
        db.session.commit()

        flash("Consultation ajoutée avec succès.", "success")
        return redirect(url_for("medical_records.detail", patient_id=patient.id, record_id=record.id))

    return render_template("medical_records/consultation_form.html", patient=patient, record=record)


@medical_records_bp.route("/<int:record_id>/diagnosis", methods=["GET", "POST"])
@login_required
def add_diagnosis(patient_id, record_id):
    """Ajoute un diagnostic dans un dossier médical."""
    patient = _get_patient_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    record = _get_record_or_404(patient_id, record_id)

    if request.method == "POST":
        code = request.form.get("code", "").strip()
        description = request.form.get("description", "").strip()

        if not description:
            flash("La description du diagnostic est obligatoire.", "danger")
            return render_template(
                "medical_records/diagnosis_form.html",
                patient=patient,
                record=record,
            )

        diagnosis = Diagnosis(
            medical_record_id=record.id,
            code=code or None,
            description=description,
            created_by_id=current_user.id,
        )

        db.session.add(diagnosis)
        db.session.commit()

        flash("Diagnostic ajouté avec succès.", "success")
        return redirect(url_for("medical_records.detail", patient_id=patient.id, record_id=record.id))

    return render_template("medical_records/diagnosis_form.html", patient=patient, record=record)


@medical_records_bp.route("/<int:record_id>/treatment", methods=["GET", "POST"])
@login_required
def add_treatment(patient_id, record_id):
    """Ajoute un traitement dans un dossier médical."""
    patient = _get_patient_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    record = _get_record_or_404(patient_id, record_id)

    if request.method == "POST":
        medication = request.form.get("medication", "").strip()
        dosage = request.form.get("dosage", "").strip()
        duration = request.form.get("duration", "").strip()
        instructions = request.form.get("instructions", "").strip()

        if not all([medication, dosage]):
            flash("Le médicament et la posologie sont obligatoires.", "danger")
            return render_template(
                "medical_records/treatment_form.html",
                patient=patient,
                record=record,
            )

        treatment = Treatment(
            medical_record_id=record.id,
            medication=medication,
            dosage=dosage,
            duration=duration or None,
            instructions=instructions,
            created_by_id=current_user.id,
        )

        db.session.add(treatment)
        db.session.commit()

        flash("Traitement ajouté avec succès.", "success")
        return redirect(url_for("medical_records.detail", patient_id=patient.id, record_id=record.id))

    return render_template("medical_records/treatment_form.html", patient=patient, record=record)


@medical_records_bp.route("/<int:record_id>/delete", methods=["POST"])
@login_required
def delete(patient_id, record_id):
    """Supprime un dossier médical et ses éléments associés."""
    patient = _get_patient_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    record = _get_record_or_404(patient_id, record_id)

    db.session.delete(record)
    db.session.commit()

    AccessLog.record_access(record, current_user, "record_deleted", request)

    flash("Dossier médical supprimé avec succès.", "success")
    return redirect(url_for("medical_records.index", patient_id=patient.id))
