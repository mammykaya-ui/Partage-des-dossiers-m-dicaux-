from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user


# Blueprint principal pour la page d'accueil de l'application.
main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Affiche l'accueil ou redirige vers le tableau de bord si l'utilisateur est connecté."""
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))

    return render_template("main/index.html")
