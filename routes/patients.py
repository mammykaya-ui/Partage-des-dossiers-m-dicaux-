from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from database import db
from models import MedicalRecord, Patient


# Blueprint dédié à la gestion des patients.
patients_bp = Blueprint("patients", __name__, url_prefix="/patients")


def _can_access_patient(patient):
    """Vérifie si l'utilisateur actuel peut accéder au patient."""
    if patient.health_facility_id == current_user.health_facility_id:
        return True

    return patient.created_by_id == current_user.id


def _parse_date(value):
    """Convertit une chaîne de date au format YYYY-MM-DD en objet date."""
    if not value:
        return None

    return datetime.strptime(value, "%Y-%m-%d").date()


@patients_bp.route("/")
@login_required
def index():
    """Liste les patients accessibles par l'utilisateur connecté."""
    patients = Patient.query.filter_by(
        health_facility_id=current_user.health_facility_id
    ).order_by(Patient.created_at.desc()).all()

    return render_template("patients/index.html", patients=patients)


def _get_treatment_facilities(patient):
    """Retourne les structures où le patient a déjà eu un dossier médical."""
    facility_ids = MedicalRecord.query.with_entities(
        MedicalRecord.health_facility_id
    ).filter_by(patient_id=patient.id).distinct().all()

    facilities = []
    for (facility_id,) in facility_ids:
        from models import HealthFacility

        facility = HealthFacility.query.get(facility_id)
        if facility:
            facilities.append(facility)

    return facilities


def _prepare_external_patients(patients):
    """Prépare les patients externes avec leurs hôpitaux de traitement."""
    prepared = []

    for patient in patients:
        prepared.append({
            "patient": patient,
            "facilities": _get_treatment_facilities(patient),
        })

    return prepared


@patients_bp.route("/search")
@login_required
def search():
    """Recherche un patient dans sa structure et dans les autres structures."""
    query = request.args.get("q", "").strip()
    search_term = f"%{query}%" if query else ""

    own_patients = []
    external_patients = []

    if search_term:
        own_filter = or_(
            Patient.national_id.ilike(search_term),
            Patient.first_name.ilike(search_term),
            Patient.last_name.ilike(search_term),
        )

        external_filter = or_(
            Patient.national_id.ilike(search_term),
            Patient.first_name.ilike(search_term),
            Patient.last_name.ilike(search_term),
        )

        own_patients = Patient.query.filter(
            Patient.health_facility_id == current_user.health_facility_id,
            own_filter,
        ).order_by(Patient.created_at.desc()).limit(10).all()

        external_raw_patients = Patient.query.filter(
            Patient.health_facility_id != current_user.health_facility_id,
            external_filter,
        ).order_by(Patient.created_at.desc()).limit(10).all()

        external_patients = _prepare_external_patients(external_raw_patients)

    return render_template(
        "patients/search.html",
        query=query,
        own_patients=own_patients,
        external_patients=external_patients,
    )


@patients_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    """Crée un nouveau patient dans la structure de l'utilisateur connecté."""
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        national_id = request.form.get("national_id", "").strip().upper()
        sex = request.form.get("sex", "")
        date_of_birth = _parse_date(request.form.get("date_of_birth", ""))
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not all([first_name, last_name, national_id, sex]):
            flash("Les champs obligatoires doivent être remplis.", "danger")
            return render_template("patients/form.html", patient=None)

        if sex not in ["M", "F", "Autre"]:
            flash("Le sexe renseigné n'est pas valide.", "danger")
            return render_template("patients/form.html", patient=None)

        existing_patient = Patient.query.filter_by(national_id=national_id).first()
        if existing_patient:
            flash("Un patient existe déjà avec cet identifiant national.", "danger")
            return render_template("patients/form.html", patient=None)

        patient = Patient(
            first_name=first_name,
            last_name=last_name,
            national_id=national_id,
            sex=sex,
            date_of_birth=date_of_birth,
            phone=phone,
            address=address,
            health_facility_id=current_user.health_facility_id,
            created_by_id=current_user.id,
        )

        db.session.add(patient)
        db.session.commit()

        flash("Patient créé avec succès.", "success")
        return redirect(url_for("patients.detail", patient_id=patient.id))

    return render_template("patients/form.html", patient=None)


@patients_bp.route("/<int:patient_id>")
@login_required
def detail(patient_id):
    """Affiche le détail d'un patient."""
    patient = Patient.query.get_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    return render_template("patients/detail.html", patient=patient)


@patients_bp.route("/<int:patient_id>/edit", methods=["GET", "POST"])
@login_required
def edit(patient_id):
    """Modifie les informations d'un patient."""
    patient = Patient.query.get_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    if request.method == "POST":
        patient.first_name = request.form.get("first_name", "").strip()
        patient.last_name = request.form.get("last_name", "").strip()
        patient.sex = request.form.get("sex", "")
        patient.date_of_birth = _parse_date(request.form.get("date_of_birth", ""))
        patient.phone = request.form.get("phone", "").strip()
        patient.address = request.form.get("address", "").strip()
        patient.health_facility_id = current_user.health_facility_id

        if not all([patient.first_name, patient.last_name, patient.sex]):
            flash("Les champs obligatoires doivent être remplis.", "danger")
            return render_template("patients/form.html", patient=patient)

        if patient.sex not in ["M", "F", "Autre"]:
            flash("Le sexe renseigné n'est pas valide.", "danger")
            return render_template("patients/form.html", patient=patient)

        db.session.commit()

        flash("Patient modifié avec succès.", "success")
        return redirect(url_for("patients.detail", patient_id=patient.id))

    return render_template("patients/form.html", patient=patient)


@patients_bp.route("/<int:patient_id>/delete", methods=["POST"])
@login_required
def delete(patient_id):
    """Supprime un patient et ses dépendances associées."""
    patient = Patient.query.get_or_404(patient_id)

    if not _can_access_patient(patient):
        abort(403)

    db.session.delete(patient)
    db.session.commit()

    flash("Patient supprimé avec succès.", "success")
    return redirect(url_for("patients.index"))
