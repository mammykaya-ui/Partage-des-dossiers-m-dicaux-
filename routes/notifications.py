from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from database import db
from models import Notification


# Blueprint dédié aux notifications internes.
notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@notifications_bp.route("/")
@login_required
def index():
    """Affiche les notifications de la structure de l'utilisateur."""
    notifications = Notification.query.filter_by(
        facility_id=current_user.health_facility_id
    ).order_by(Notification.created_at.desc()).all()

    return render_template("notifications/index.html", notifications=notifications)


@notifications_bp.route("/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_read(notification_id):
    """Marque une notification comme lue."""
    notification = Notification.query.get_or_404(notification_id)

    if notification.facility_id != current_user.health_facility_id:
        abort(403)

    notification.is_read = True
    db.session.commit()

    flash("Notification marquée comme lue.", "success")
    return redirect(url_for("notifications.index"))


@notifications_bp.route("/read-all", methods=["POST"])
@login_required
def mark_all_read():
    """Marque toutes les notifications comme lues."""
    Notification.query.filter_by(
        facility_id=current_user.health_facility_id,
        is_read=False,
    ).update({"is_read": True})
    db.session.commit()

    flash("Toutes les notifications ont été marquées comme lues.", "success")
    return redirect(url_for("notifications.index"))
