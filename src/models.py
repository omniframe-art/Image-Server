from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

from database import db

class Artist(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.Integer, nullable=False)
    artworks = db.relationship('Artwork', backref='artist', lazy=True)

class Artwork(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    original_filename = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.Integer, nullable=False)
    artist_id = db.Column(db.Integer, db.ForeignKey('artist.id'), nullable=False)
    horizontal = db.Column(db.Boolean, default=True)
    # Image adjustment parameters
    brightness = db.Column(db.Float, default=1.0)
    contrast = db.Column(db.Float, default=1.0)
    sharpness = db.Column(db.Float, default=1.0)
    highlights = db.Column(db.Float, default=1.0)
    shadows = db.Column(db.Float, default=1.0)
    invert = db.Column(db.Boolean, default=False) 


class Device(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    serial_number = db.Column(db.String(50), unique=True, nullable=False)
    ip_address = db.Column(db.String(50), nullable=False)
    version = db.Column(db.String(50), nullable=False)
    image_que = db.Column(db.Text, nullable=False, default='[]')  
    battery_voltage = db.Column(db.Float, nullable=False, default=0.0)
    solar_voltage = db.Column(db.Float, nullable=False, default=0.0)

    def to_dict(self):
        queue = json.loads(self.image_que)
        return {
            'serial_number': self.serial_number,
            'ip_address': self.ip_address,
            'version': self.version,
            'images': [item[0] for item in queue], 
            'battery_voltage': self.battery_voltage,
            'solar_voltage': self.solar_voltage
        }