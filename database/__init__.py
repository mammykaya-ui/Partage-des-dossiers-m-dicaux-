from flask_sqlalchemy import SQLAlchemy


# Instance SQLAlchemy réutilisée dans toute l'application.
# Les modèles l'importeront pour déclarer les tables.
db = SQLAlchemy()
