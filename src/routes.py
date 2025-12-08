from flask import Flask, request, jsonify, render_template, send_file, session, Blueprint, current_app
from werkzeug.utils import secure_filename
from botocore.exceptions import ClientError
from io import BytesIO
import time
import boto3
import os
from PIL import Image
from datetime import datetime, timedelta, timezone
from flask_apscheduler import APScheduler
import json


from image_processing.processor import ImageProcessor
from device_db import Device  # Import the Device model
from database import db
from config import Config

from device_db import *

main_bp = Blueprint('main', __name__)

# AWS S3 configuration
s3 = boto3.client(
    's3',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=Config.AWS_REGION
)

SHADES = 16
FRAMES = 30

gallery_bucket = Config.GALLERY_BUCKET
firmware_bucket = Config.FIRMWARE_BUCKET

GALLERY_URL = Config.GALLERY_URL

WAVEFORM_FILE = 'waveform.bin'  # Binary file containing the waveform data
WAVEFORM_SIZE = SHADES * FRAMES  # Size of the waveform array

Image.MAX_IMAGE_PIXELS = 400000000  # Or your desired limit

scheduler = APScheduler()

def check_and_update_queues():
    """
    Checks all device queues and ensures 24-hour intervals between items.
    Only removes expired first item after adjusting intervals.
    Runs every 15 minutes.
    """
    current_time = datetime.now(timezone.utc)
    duration_hours = 24
    
    devices = Device.query.all()
    for device in devices:
       
        queue = json.loads(device.image_que)
        updated = False
        
        if queue:
            expiry_time = datetime.fromisoformat(queue[0][1])
            if expiry_time.tzinfo is None:
                expiry_time = expiry_time.replace(tzinfo=timezone.utc)
            
            if expiry_time < current_time:
                queue.pop(0)
                updated = True
        
        if updated:
            device.image_que = json.dumps(queue)
            db.session.commit()
            

def init_scheduler(app):
    scheduler.init_app(app)
    scheduler.start()
    
    def check_queues_with_context():
        with app.app_context():
            check_and_update_queues()
            
    scheduler.add_job(
        id='check_queues',
        func=check_queues_with_context,
        trigger='interval',
        minutes=15
    )

@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/waveform-editor')
def waveform_editor():
    return render_template('waveform.html')


#==========

@main_bp.route('/add-image/<serial_number>/<image_name>/<int:index>', methods=['POST'])
def add_image(serial_number, image_name, index):
    duration_hours = 24
    with db.session.begin():
        device = Device.query.filter_by(serial_number=serial_number).first()
        if not device:
            return False, "Device not found"

        queue = json.loads(device.image_que)
        

        if queue and len(queue) > index-1 and queue[index-1][1] and index > 0:
            try:
                until = (datetime.fromisoformat(queue[index-1][1]) + timedelta(hours=duration_hours)).isoformat()
            except ValueError:
                until = (datetime.now(timezone.utc) + timedelta(hours=duration_hours)).isoformat()
        else:
            until = (datetime.now(timezone.utc) + timedelta(hours=duration_hours)).isoformat()

        # Extend queue if needed
        while len(queue) <= index:
            queue.append(["NULL", None])

        queue[index] = [image_name, until]
        device.image_que = json.dumps(queue)
        db.session.commit()
        return jsonify({'message': "Image updated successfully"}), 200

#add_first
@main_bp.route('/add-next/<serial_number>/<image_name>', methods=['POST'])
def add_next(serial_number, image_name):
    duration_hours = 24
    with db.session.begin():
        device = Device.query.filter_by(serial_number=serial_number).first()
        if not device:
            return jsonify({'message': 'Device not found'}), 404

        queue = json.loads(device.image_que)
        if queue:
            until = (datetime.fromisoformat(queue[0][1]) + timedelta(hours=duration_hours)).isoformat()
            queue.insert(1, [image_name, until])
        else:
            until = (datetime.now(timezone.utc) + timedelta(hours=duration_hours)).isoformat()
            queue.append([image_name, until])
        
        device.image_que = json.dumps(queue)
        db.session.commit()
        return jsonify({'message': "Image updated successfully"}), 200

#add_last
@main_bp.route('/add-last/<serial_number>/<image_name>', methods=['POST'])
def add_last(serial_number, image_name):
    duration_hours = 24
    with db.session.begin():
        device = Device.query.filter_by(serial_number=serial_number).first()
        if not device:
            return jsonify({'message': 'Device not found'}), 404
        
        queue = json.loads(device.image_que)
        if queue:
            until = (datetime.fromisoformat(queue[-1][1]) + timedelta(hours=duration_hours)).isoformat()
            queue.append([image_name, until])
        else:
            until = (datetime.now(timezone.utc) + timedelta(hours=duration_hours)).isoformat()
            queue.append([image_name, until])
        
        device.image_que = json.dumps(queue)
        db.session.commit()
        return jsonify({'message': "Image updated successfully"}), 200


@main_bp.route('/remove-from-queue/<serial_number>/<index>', methods=['POST'])
def remove_from_queue(serial_number, index):
    try:
        index = int(index)  # Convert string to integer
        with db.session.begin():
            device = Device.query.filter_by(serial_number=serial_number).first()
            if not device:
                return jsonify({'message': 'Device not found'}), 404

            queue = json.loads(device.image_que)
            if 0 <= index < len(queue):  # Check if index is valid
                queue.pop(index)
                device.image_que = json.dumps(queue)
                db.session.commit()
                return jsonify({'message': 'Image removed successfully'}), 200
            else:
                return jsonify({'message': 'Invalid queue index'}), 400
    except ValueError:
        return jsonify({'message': 'Invalid index format'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': str(e)}), 500


@main_bp.route('/hello', methods=['GET'])
def hello():
    return jsonify({'server_response': 'hello there'}), 200

@main_bp.route('/sync', methods=['POST'])
def sync():
    serial_number = request.headers.get('Serial')
    if not serial_number:
        return jsonify({'error': 'Missing Serial header'}), 400
    
    data = request.json
    bat_vol = round(data.get('batVol') * 0.001333, 2)
    #sol_vol = round(data.get('solVol') * 0.003, 2) #for v4
    sol_vol = round(data.get('solVol') * 0.001333, 2) #for v5
    cur_img = data.get('CurImg')
    
    if bat_vol is None or sol_vol is None or cur_img is None:
        return jsonify({'error': 'Missing required fields'}), 400
        
    log_voltage_measurement(serial_number, bat_vol, sol_vol)
    
    device = Device.query.filter_by(serial_number=serial_number).first()

    if device:
        queue = json.loads(device.image_que)
        output_queue = [item[0] for item in queue[:4]]
        output_queue.extend(['Salvador_Dali^Sketches.bin'] * (4 - len(output_queue)))

    response = {
        "time": int(time.time()),
        "baseUrl": GALLERY_URL,
        "fw": get_latest_firmware_version(),
        "waveform": 1,
        "active": False,
        "queue": output_queue
    }
    
    return jsonify(response), 200

@main_bp.route('/update-voltages/<serial_number>/<bat_vol>/<sol_vol>', methods=['POST'])
def update_voltages(serial_number, bat_vol, sol_vol):
    try:
        # Wrap both voltage updates in a single transaction
        with db.session.begin():
            set_battery_voltage(serial_number, bat_vol)
            set_solar_voltage(serial_number, sol_vol)
        return ('', 200)
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@main_bp.route('/voltage-history/<serial_number>', methods=['GET'])
def get_device_voltage_history(serial_number):
    resolution = request.args.get('resolution', '1h')  
    history = get_voltage_history(serial_number, resolution)
    return jsonify({'history': history}), 200
    

@main_bp.route('/check-updates/<serial_number>', methods=['GET'])
def check_updates(serial_number):
    image_que = get_image_que(serial_number)
    return jsonify({'image_que': image_que}), 200


@main_bp.route('/get-waveform', methods=['GET'])
def get_waveform():
    if not os.path.exists(WAVEFORM_FILE):
        return jsonify({"error": "Waveform file not found"}), 404
    
    try:
        with open(WAVEFORM_FILE, 'rb') as f:
            waveform_data = f.read(WAVEFORM_SIZE)
        
        if len(waveform_data) != WAVEFORM_SIZE:
            return jsonify({"error": "Waveform file is of incorrect size"}), 500
        
        # Return raw binary data instead of JSON
        return waveform_data, 200, {
            'Content-Type': 'application/octet-stream',
            'Content-Length': str(WAVEFORM_SIZE)
        }
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@main_bp.route('/set-waveform', methods=['POST'])
def set_waveform():
    data = request.json

    if 'waveform' not in data or len(data['waveform']) != WAVEFORM_SIZE:
        return jsonify({"error": "Invalid waveform data"}), 400

    try:
        # Convert the list of integers to a bytearray
        waveform_data = bytearray(data['waveform'])

        # Write the waveform data to the binary file
        with open(WAVEFORM_FILE, 'wb') as f:
            f.write(waveform_data)

        return jsonify({"success": True})

    except Exception as e:
        return jsonify({"error": str(e)}), 500



@main_bp.route('/list-images', methods=['GET'])
def list_images():
    try:
        response = s3.list_objects_v2(Bucket=gallery_bucket)
        if 'Contents' in response:
            images = [f"{item['Key']}" for item in response['Contents']]
            return jsonify({'images': images}), 200
        return jsonify({'message': 'No images found'}), 200
    except Exception as e:
        return jsonify({'message': 'Failed to list images', 'error': str(e)}), 500

# Device-related endpoints
@main_bp.route('/add-device', methods=['POST'])
def add_device_endpoint():
    data = request.get_json()
    serial_number = data.get('serial_number')
    ip_address = data.get('ip_address')
    if serial_number and ip_address:
        add_device(serial_number, ip_address)
        return jsonify({'message': 'Device added/updated successfully'}), 200
    return jsonify({'message': 'Missing serial_number or ip_address'}), 400

@main_bp.route('/get-devices', methods=['GET'])
def get_devices():
    devices = get_all_devices()
    return jsonify({'devices': devices}), 200

@main_bp.route('/get-device/<serial_number>', methods=['GET'])
def get_device(serial_number):
    device = get_device_by_serial(serial_number)
    if device:
        return jsonify({'device': device}), 200
    return jsonify({'message': 'Device not found'}), 404

@main_bp.route('/connect', methods=['POST'])
def connect_device():
    data = request.get_json()
    serial_number = data.get('serial')
    ip_address = data.get('ip')
    version = data.get('version')
    if serial_number and ip_address and version:
        add_device(serial_number, ip_address, version)
        return jsonify({'message': 'Device connected successfully'}), 200
    return jsonify({'message': 'Missing serial_number or ip_address or version'}), 400


def get_latest_firmware_version():
    try:
        response = s3.get_object(Bucket=firmware_bucket, Key='version.txt')
        version = response['Body'].read().decode('utf-8').strip()
        return version
    except ClientError as e:
        print(f"Error fetching version.txt: {e}")
        return None

def get_firmware_url():
    return f'https://{firmware_bucket}.s3.amazonaws.com/firmware.bin'


@main_bp.route('/check-version/<serial>', methods=['GET'])
def check_version(serial):
    version = get_latest_firmware_version()
    if version is None:
        return jsonify({"error": "Unable to fetch latest firmware version"}), 500
    
    firmware_url = get_firmware_url()
    
    response = {
        "url": firmware_url,
        "version": version
    }
    return jsonify(response), 200


@main_bp.route('/delete-image/<image_name>', methods=['DELETE'])
def delete_image(image_name):
    try:
        s3.delete_object(Bucket=gallery_bucket, Key=image_name)
        return jsonify({'success': True, 'message': 'Image deleted successfully'}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@main_bp.route('/get-image-que/<serial_number>', methods=['GET'])
def get_image_que(serial_number):
    device = Device.query.filter_by(serial_number=serial_number).first()
    if device:
        queue = json.loads(device.image_que)
        return jsonify({'queue': queue}), 200
    return jsonify({'message': 'Device not found'}), 404
