from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from datetime import datetime

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    license_plate = db.Column(db.String(20))
    wallet_balance = db.Column(db.Float, default=0.0)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def add_balance(self, amount):
        self.wallet_balance += amount
        db.session.commit()

    def deduct_balance(self, amount):
        if self.wallet_balance >= amount:
            self.wallet_balance -= amount
            db.session.commit()
            return True
        return False

class ParkingSlot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slot_number = db.Column(db.Integer, unique=True, nullable=False)
    size = db.Column(db.String(20), nullable=False)   # 'small' or 'large'
    status = db.Column(db.String(20), default='available')
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)

class ParkingSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey('parking_slot.id'), nullable=False)
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='active')   # active, completed, payment_pending
    cost = db.Column(db.Float, default=0.0)
    payment_status = db.Column(db.String(20), default='unpaid')

    user = db.relationship('User', backref=db.backref('sessions', lazy=True))
    slot = db.relationship('ParkingSlot', backref=db.backref('sessions', lazy=True))

class PaymentTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey('parking_session.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    method = db.Column(db.String(20), default='wallet')

class GateLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('parking_session.id'), nullable=True)
    gate_type = db.Column(db.String(20), nullable=False)   # 'entry' or 'exit'
    command = db.Column(db.String(20))                     # 'open' or 'close'
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    success = db.Column(db.Boolean, default=True)

class ParkingRequest(db.Model):   # <-- New model
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')   # pending, processed, cancelled

    user = db.relationship('User', backref=db.backref('requests', lazy=True))