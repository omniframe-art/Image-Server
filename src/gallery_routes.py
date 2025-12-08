from flask import Blueprint, jsonify, request, render_template
from database import db
from models import Artist, Artwork
from image_processing.processor import ImageProcessor



# Create a blueprint with a URL prefix
gallery_bp = Blueprint('gallery', __name__, url_prefix='/gallery')

@gallery_bp.route('/')
def index():
    return render_template('gallery.html')


@gallery_bp.route('/list-images', methods=['GET'])
def list_images():
    try:
        artworks = Artwork.query.join(Artist).all()
        artwork_list = [{
            'id': artwork.id,
            'title': artwork.title,
            'artist_name': artwork.artist.name,
            'created_at': artwork.created_at,
            'filename': artwork.original_filename
        } for artwork in artworks]
        
        response = jsonify({'artworks': artwork_list})
        response.headers['Content-Type'] = 'application/json'
        return response, 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@gallery_bp.route('/delete-artwork/<artwork_id>', methods=['DELETE'])
def delete_artwork(artwork_id):
    try:
        artwork = Artwork.query.get(artwork_id)
        db.session.delete(artwork)
        db.session.commit()
        return jsonify({'success': True, 'message': 'Artwork deleted successfully'}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@gallery_bp.route('/create-artist', methods=['POST'])
def create_artist():
    artist_name = request.form.get('artist_name')
    if not artist_name:
        return jsonify({"error": "Artist name is required"}), 400

    try:
        # Check if artist already exists
        existing_artist = Artist.query.filter_by(name=artist_name).first()
        if existing_artist:
            return jsonify({"error": "Artist already exists"}), 400

        # Create new artist
        new_artist = Artist(name=artist_name)
        db.session.add(new_artist)
        db.session.commit()
        return jsonify({"success": True, "artist_id": new_artist.id}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500 