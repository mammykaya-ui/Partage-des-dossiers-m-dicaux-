from flask import Flask
from flask_login import LoginManager

from config import Config
from database import db
from routes.auth import auth_bp
from routes.main import main_bp
from routes.medical_records import medical_records_bp
from routes.notifications import notifications_bp
from routes.patients import patients_bp
from routes.sharing import sharing_bp
import models


# Initialisation globale de Flask-Login.
# Le chargeur d'utilisateur est défini ici pour être réutilisé par toute l'application.
login_manager = LoginManager()


@login_manager.user_loader
def load_user(user_id):
    """Charge un utilisateur depuis la base de données par son identifiant."""
    from models import User

    return User.query.get(int(user_id))


def create_app():
    """Crée et configure l'application Flask."""
    app = Flask(__name__)

    # Charge les paramètres depuis config.py.
    app.config.from_object(Config)

    # Initialise les extensions Flask.
    db.init_app(app)
    login_manager.init_app(app)

    # Redirige les utilisateurs non connectés vers la page de connexion.
    login_manager.login_view = "auth.login"

    # Enregistre les blueprints de l'application.
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(patients_bp)
    app.register_blueprint(medical_records_bp)
    app.register_blueprint(sharing_bp)
    app.register_blueprint(notifications_bp)

    # Les prochaines étapes prépareront le déploiement sur Render.

    # Crée les tables en base de données si elles n'existent pas encore.
    with app.app_context():
        db.create_all()

    return app

# Crée l'application pour Gunicorn
app = create_app()


if __name__ == "__main__":
    app.run(debug=Config.FLASK_ENV == "development")
