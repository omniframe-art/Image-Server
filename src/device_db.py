import json
from sqlalchemy.exc import OperationalError
from sqlalchemy import text, func
from datetime import datetime, timedelta, timezone
from models import *

class VoltageMeasurement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    serial_number = db.Column(db.String(50), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.now(timezone.utc))
    battery_voltage = db.Column(db.Float, nullable=False)
    solar_voltage = db.Column(db.Float, nullable=False)


def add_device(serial_number, ip_address, version):
    with db.session.begin():
        device = Device.query.filter_by(serial_number=serial_number).first()
        if device:
            device.ip_address = ip_address
            device.version = version
        else:
            device = Device(serial_number=serial_number, ip_address=ip_address, version=version)
            db.session.add(device)
        db.session.commit()


def update_image_at_index(serial_number, image_name, index, duration_hours=24):
    with db.session.begin():
        device = Device.query.filter_by(serial_number=serial_number).first()
        if not device:
            return False, "Device not found"

        queue = json.loads(device.image_que)
        if queue and len(queue) > index-1 and queue[index-1][1]:
            try:
                until = (datetime.fromisoformat(queue[index-1][1]) + timedelta(hours=duration_hours)).isoformat()
            except ValueError:
                # If timestamp is invalid, use current time
                until = (datetime.now(timezone.utc) + timedelta(hours=duration_hours)).isoformat()
        else:
            until = (datetime.now(timezone.utc) + timedelta(hours=duration_hours)).isoformat()

        # Extend queue if needed
        while len(queue) <= index:
            queue.append(["NULL", None])

        queue[index] = [image_name, until]
        device.image_que = json.dumps(queue)
        db.session.commit()
        return True, "Image updated successfully"


def append_to_queue(serial_number, image_name, duration_hours=24):
    with db.session.begin():
        device = Device.query.filter_by(serial_number=serial_number).first()
        if not device:
            return False, "Device not found"

        until = None
        if device.image_que:
            until = (datetime.fromisoformat(device.image_que[-1][1]) + timedelta(hours=duration_hours)).isoformat()
        else:
            until = (datetime.now(timezone.utc) + timedelta(hours=duration_hours)).isoformat()

        queue = json.loads(device.image_que)
        queue.append([image_name, until])
        device.image_que = json.dumps(queue)
        db.session.commit()
        return True, "Image added successfully"



def cleanup_expired_images():
    """Function to clean up expired images in queues"""
    with db.session.begin():
        devices = Device.query.all()
        current_time = datetime.now(timezone.utc)
        
        for device in devices:
            queue = json.loads(device.image_que)
            original_length = len(queue)
            
            # Remove expired items
            queue = [
                item for item in queue 
                if not item[1] or datetime.fromisoformat(item[1]) > current_time
            ]
            
            if len(queue) != original_length:
                device.image_que = json.dumps(queue)
        
        db.session.commit()



def log_voltage_measurement(serial_number, battery_voltage, solar_voltage):
    with db.session.begin():  # Start a transaction
        device = Device.query.filter_by(serial_number=serial_number).first()
        if device:
            device.battery_voltage = float(battery_voltage)
            device.solar_voltage = float(solar_voltage)

        measurement = VoltageMeasurement(
            serial_number=serial_number,
            battery_voltage=battery_voltage,
            solar_voltage=solar_voltage,
            timestamp=datetime.now(timezone.utc)  # Explicitly set timestamp
        )
        db.session.add(measurement)
        db.session.commit()

def get_voltage_history(serial_number, resolution='1h'):
    """
    Get voltage history with specified resolution:
    - 1h: hourly averages
    - 1d: daily averages
    - 1w: weekly averages
    - max: all-time hourly averages
    """
    # Define time buckets based on resolution
    if resolution == '1h':
        time_bucket = func.strftime('%Y-%m-%d %H:00:00', VoltageMeasurement.timestamp)
        start_time = datetime.now(timezone.utc) - timedelta(hours=24)  # Exactly 24 hours
    elif resolution == '1d':
        time_bucket = func.strftime('%Y-%m-%d', VoltageMeasurement.timestamp)
        start_time = datetime.now(timezone.utc) - timedelta(days=30)
    elif resolution == '1w':
        time_bucket = func.strftime('%Y-%W', VoltageMeasurement.timestamp)
        start_time = datetime.now(timezone.utc) - timedelta(weeks=52)  # Last 52 weeks
    else:  # 'max' - all time hourly averages
        time_bucket = func.strftime('%Y-%m-%d %H:00:00', VoltageMeasurement.timestamp)
        start_time = datetime.min  # From the beginning of time

    # Query with aggregation
    history = db.session.query(
        time_bucket.label('period'),
        func.avg(VoltageMeasurement.battery_voltage).label('avg_battery'),
        func.avg(VoltageMeasurement.solar_voltage).label('avg_solar'),
        func.count(VoltageMeasurement.id).label('sample_count')
    ).filter(
        VoltageMeasurement.serial_number == serial_number,
        VoltageMeasurement.timestamp >= start_time
    ).group_by(
        time_bucket
    ).order_by(
        time_bucket.asc()  # Changed to ascending for better visualization
    ).all()

    return [{
        'period': entry.period,
        'battery_voltage': round(entry.avg_battery, 2),
        'solar_voltage': round(entry.avg_solar, 2),
        'sample_count': entry.sample_count
    } for entry in history]


def get_all_devices():
    devices = Device.query.all()
    return [device.to_dict() for device in devices]

def get_device_by_serial(serial_number):
    device = Device.query.filter_by(serial_number=serial_number).first()
    if device:
        return device.to_dict()
    return None