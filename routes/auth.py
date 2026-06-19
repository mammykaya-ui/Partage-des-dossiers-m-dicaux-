from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from database import db
from models import HealthFacility, User


# Blueprint dédié à l'authentification.
# Le préfixe /auth évite les collisions avec les autres routes.
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _get_or_create_facility(name):
    """Crée ou récupère une structure de santé par son nom."""
    normalized_name = " ".join(name.split())

    facility = HealthFacility.query.filter_by(name=normalized_name).first()
    if facility:
        return facility

    facility = HealthFacility(
        name=normalized_name,
        facility_type="centre_medical",
    )
    db.session.add(facility)
    db.session.commit()

    return facility


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Inscription d'un médecin ou d'un membre du personnel médical."""
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        password_confirm = request.form.get("password_confirm", "")
        role = request.form.get("role", "personnel")
        health_facility_name = request.form.get("health_facility_name", "").strip()

        if not all([first_name, last_name, email, password, health_facility_name]):
            flash("Tous les champs obligatoires doivent être remplis.", "danger")
            return render_template("auth/register.html")

        if password != password_confirm:
            flash("Les deux mots de passe ne correspondent pas.", "danger")
            return render_template("auth/register.html")

        if role not in ["medecin", "personnel"]:
            flash("Le rôle sélectionné n'est pas valide.", "danger")
            return render_template("auth/register.html")

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("Un compte existe déjà avec cette adresse email.", "danger")
            return render_template("auth/register.html")

        health_facility = _get_or_create_facility(health_facility_name)

        user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            role=role,
            health_facility_id=health_facility.id,
        )
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash("Compte créé avec succès. Vous pouvez maintenant vous connecter.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Connexion sécurisée d'un utilisateur authentifié."""
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password) and user.is_active:
            login_user(user, remember=remember)
            flash("Connexion réussie.", "success")

            next_page = request.args.get("next")
            if next_page:
                return redirect(next_page)
            return redirect(url_for("auth.dashboard"))

        flash("Adresse email ou mot de passe incorrect.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Déconnexion de l'utilisateur actuel."""
    logout_user()
    flash("Déconnexion réussie.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/dashboard")
@login_required
def dashboard():
    """Page privée affichée uniquement aux utilisateurs connectés."""
    return render_template("auth/dashboard.html", user=current_user)
