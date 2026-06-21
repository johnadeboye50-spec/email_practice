from datetime import datetime
from sqlalchemy import Enum
from pkg import db 

class User(db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key = True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), unique=True, nullable=False)
    email_verified = db.Column(db.Boolean, default=False)
    email_verified_at = db.Column(db.DateTime, nullable=True)
    email_verification_token = db.Column(db.String(255), nullable=True)
    email_verification_expires_at = db.Column(db.DateTime, nullable=True)
    password_reset_token = db.Column(db.String(255), nullable =True)
    password_reset_expires_at = db.Column(db.DateTime, nullable=True)