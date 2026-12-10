
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Initialize SQLAlchemy
db = SQLAlchemy()


class Violation(db.Model):
    __tablename__ = "violations"

    # Primary Key
    id = db.Column(db.Integer, primary_key=True)

    # Vehicle Details
    vehicle_number = db.Column(
        db.String(20),
        nullable=False
    )

    # Violation Details
    violation_type = db.Column(
        db.String(100),
        nullable=False
    )

    location = db.Column(
        db.String(150),
        nullable=False
    )

    # Date of Violation
    date = db.Column(
        db.String(20),
        nullable=False
    )

    # Fine Amount
    fine_amount = db.Column(
        db.Integer,
        nullable=False
    )

    # Payment Status
    status = db.Column(
        db.String(20),
        default="Unpaid",
        nullable=False
    )

    # QR Code Image Name
    qr_image = db.Column(
        db.String(200),
        nullable=True
    )

    # Evidence Image Name
    evidence_image = db.Column(
        db.String(200),
        nullable=True
    )

    # Record Created Time
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # String Representation
    def __repr__(self):
        return f"<Violation {self.vehicle_number}>"