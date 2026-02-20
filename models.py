from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.String(100), unique=True)
    username = db.Column(db.String(100))
    first_name = db.Column(db.String(100))
    role = db.Column(db.String(20), default='guest')  # guest, admin, manager
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100))
    service_name = db.Column(db.String(100))
    description = db.Column(db.Text)
    status = db.Column(db.String(50), default='new')
    price = db.Column(db.Float, nullable=True)
    payment_details = db.Column(db.Text, nullable=True)
    payment_proof = db.Column(db.String(200), nullable=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    executor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    customer = db.relationship('User', foreign_keys=[customer_id], backref='orders_as_customer')
    executor = db.relationship('User', foreign_keys=[executor_id], backref='orders_as_executor')

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    description = db.Column(db.Text)
    price = db.Column(db.Float)
    image_preview = db.Column(db.String(200))
    image_original = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)