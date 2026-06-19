import os
from pathlib import Path


# Chemin absolu du dossier racine du projet.
BASE_DIR = Path(__file__).resolve().parent


class Config:
    """Configuration principale de l'application Flask."""

    # Clé secrète utilisée pour les sessions Flask et la sécurité des cookies.
    # En production, cette valeur doit être remplacée par une variable d'environnement.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # URI SQLite locale par défaut.
    # Render fournira normalement une variable DATABASE_URL lors du déploiement.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + str(BASE_DIR / "database" / "medical_platform.db"),
    )

    # Désactive le suivi des modifications pour éviter des coûts inutiles.
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Mode d'exécution : development ou production.
    FLASK_ENV = os.environ.get("FLASK_ENV", "development")
