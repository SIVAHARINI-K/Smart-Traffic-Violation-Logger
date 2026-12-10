import os

class Config:
    # Secret key for Flask sessions
    SECRET_KEY = "traffic_violation_secret_key"

    # SQLite database configuration
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "database.db")

    SQLALCHEMY_TRACK_MODIFICATIONS = False