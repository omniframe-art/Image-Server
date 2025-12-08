from flask import Flask, request, jsonify, render_template, send_file, session, Blueprint
from werkzeug.utils import secure_filename
from io import BytesIO
from datetime import datetime
import time
import boto3
import os
from PIL import Image

from models import Artist, Artwork

from image_processing.processor import ImageProcessor
from database import db
from config import Config

artwork_bp = Blueprint('artwork', __name__, url_prefix='/artwork')

s3 = boto3.client(
    's3',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=Config.AWS_REGION
)

gallery_bucket = Config.GALLERY_BUCKET

GALLERY_URL = Config.GALLERY_URL

Image.MAX_IMAGE_PIXELS = 400000000  # Or your desired limit

@artwork_bp.route('/')
def index():
    return render_template('add_artwork.html')

image_processors = {}

@artwork_bp.route('/upload-image', methods=['POST'])
def upload_image():
    file = request.files['image']
    filename = secure_filename(file.filename)
    file_path = f'/tmp/{filename}'
    file.save(file_path)

    try:
        s3.upload_file(file_path, gallery_bucket, filename)
        
        image_processor = ImageProcessor()
        image_processor.load_image(file_path)

        image_processors[filename] = image_processor
        return jsonify({"message": "Image uploaded successfully", "filename": filename, "horizontal": image_processor.horizontal}), 200
    except Exception as e:
        return jsonify({"error": f"Image processing failed: {str(e)}"}), 400
    finally:
            if os.path.exists(file_path):
                os.remove(file_path)


@artwork_bp.route('/load-artwork/<artwork_id>')
def load_artwork(artwork_id):
    artwork = Artwork.query.get(artwork_id)
    if not artwork:
        return jsonify({"error": "Artwork not found"}), 404

    try:
        local_path = f'/tmp/{artwork.original_filename}'  
        s3.download_file(gallery_bucket, artwork.original_filename, local_path)
    except Exception as e:
        return jsonify({"error": f"Failed to download image: {str(e)}"}), 500
    
    image_processor = ImageProcessor()
    image_processor.load_image(local_path)
    image_processors[artwork.original_filename] = image_processor

    image_processor.apply_adjustments(
        brightness=artwork.brightness,
        contrast=artwork.contrast,
        sharpness=artwork.sharpness,
        highlights=artwork.highlights,
        shadows=artwork.shadows,
        invert=artwork.invert
    )

    os.remove(local_path)
    
    return jsonify({
        "id": artwork.id,
        "title": artwork.title,
        "artist_name": artwork.artist.name,
        "original_filename": artwork.original_filename,
        "brightness": artwork.brightness,
        "contrast": artwork.contrast,
        "sharpness": artwork.sharpness,
        "highlights": artwork.highlights,
        "shadows": artwork.shadows,
        "invert": artwork.invert,
        "horizontal": artwork.horizontal
    })



@artwork_bp.route('/preview-image/<filename>', methods=['GET'])
def preview_image(filename):
    if filename not in image_processors:
        return jsonify({"error": "No image found"}), 404

    image_processor = image_processors[filename]

    if image_processor.image is None:
        return jsonify({"error": "No image loaded"}), 400

    img_io = BytesIO()
    image_processor.image.save(img_io, 'BMP')
    img_io.seek(0)

    return send_file(img_io, mimetype='image/bmp')


@artwork_bp.route('/apply-adjustments', methods=['POST'])
def apply_adjustments():
    data = request.json
    filename = data.get('filename') 
    brightness = float(data.get('brightness', 1.0)) 
    contrast = float(data.get('contrast', 1.0)) 
    sharpness = float(data.get('sharpness', 1.0))
    highlights = float(data.get('highlights', 1.0))
    shadows = float(data.get('shadows', 1.0))
    invert = data.get('invert', False)  

    if not filename or filename not in image_processors:
        return jsonify({"error": "No image loaded or invalid filename"}), 400

    image_processor = image_processors[filename]
    try:
        adjusted_image = image_processor.apply_adjustments(
            brightness=brightness,
            contrast=contrast,
            sharpness=sharpness,
            highlights=highlights,
            shadows=shadows,
            invert=invert  
        )

        img_io = BytesIO()
        adjusted_image.save(img_io, 'BMP')
        img_io.seek(0)

        return send_file(img_io, mimetype='image/bmp')
    except ValueError as e:
        return jsonify({"error": str(e)}), 500



@artwork_bp.route('/save-image', methods=['POST'])
def save_image():
    data = request.json
    filename = data.get('filename')
    artist_name = data.get('artist_name')
    artwork_name = data.get('artwork_name')
    artwork_id = data.get('artwork_id')

    if not filename or filename not in image_processors:
        return jsonify({"error": "No image loaded or invalid filename"}), 400

    try:
        # Find or create artist
        artist = Artist.query.filter_by(name=artist_name).first()
        if not artist:
            return jsonify({"error": "Artist not found"}), 404

        if artwork_id:
            existing_artwork = Artwork.query.filter_by(
                artist_id=artist.id,
                id = artwork_id
            ).first()
        else:
            existing_artwork = None

        # Get the current adjustment parameters from the image processor
        image_processor = image_processors[filename]
        
        if existing_artwork:
            # Update existing artwork
            existing_artwork.title = artwork_name
            existing_artwork.original_filename = filename
            existing_artwork.brightness = image_processor.brightness
            existing_artwork.contrast = image_processor.contrast
            existing_artwork.sharpness = image_processor.sharpness
            existing_artwork.highlights = image_processor.highlights
            existing_artwork.shadows = image_processor.shadows
            existing_artwork.invert = image_processor.invert
            existing_artwork.horizontal = image_processor.horizontal
            existing_artwork.created_at = int(time.time())
            artwork = existing_artwork
        else:
            # Create new artwork record
            artwork = Artwork(
                title=artwork_name,
                original_filename=filename,
                artist_id=artist.id,
                brightness=image_processor.brightness,
                contrast=image_processor.contrast,
                sharpness=image_processor.sharpness,
                highlights=image_processor.highlights,
                shadows=image_processor.shadows,
                invert=image_processor.invert,
                horizontal=image_processor.horizontal,
                created_at=int(time.time())
            )
            db.session.add(artwork)
            db.session.flush()

        filename = f"{artwork.id}_{artwork.created_at}"

        image_processor.compress_and_save(filename)
        
        db.session.commit()
        return jsonify({"success": True, "filename": filename}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@artwork_bp.route('/save-crop', methods=['POST'])
def save_crop():
    data = request.json
    filename = data.get('filename')
    
    if not filename or filename not in image_processors:
        return jsonify({"error": "No image loaded or invalid filename"}), 400
        
    image_processor = image_processors[filename]
    try:
        # Process the cropped image
        processed_image = image_processor.process_cropped_image()
        if processed_image:
            return jsonify({"success": True}), 200
        return jsonify({"error": "Failed to process image"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@artwork_bp.route('/delete-image/<image_name>', methods=['DELETE'])
def delete_image(image_name):
    try:
        s3.delete_object(Bucket=gallery_bucket, Key=image_name)
        return jsonify({'success': True, 'message': 'Image deleted successfully'}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@artwork_bp.route('/get-thumbnail-url/<filename>', methods=['GET'])
def get_thumbnail_url(filename):
    id = filename.split('_')[0]
    artwork = Artwork.query.get(id)
    if not artwork:
        return jsonify({"error": "Artwork not found"}), 404
    url = f"{GALLERY_URL}{artwork.original_filename}"

    return jsonify({"thumbnail": url})
