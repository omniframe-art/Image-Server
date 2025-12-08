from flask import Flask, request
from flask_cors import CORS
from gallery_routes import gallery_bp
from models import *
from routes import main_bp, init_scheduler
from database import db
from artwork_routes import artwork_bp
from device_db import *


def create_app():
    app = Flask(__name__)
    CORS(app)
    app.config.from_object('config.Config')
    db.init_app(app)

    with app.app_context():
        db.create_all()

        # Automatically add missing columns for all models
        with db.engine.connect() as connection:
            for model in [Device, Artwork, Artist]:  # Add models to check
                for column in model.__table__.columns:
                    try:
                        connection.execute(text(f'SELECT {column.name} FROM {model.__tablename__} LIMIT 1'))
                    except OperationalError:
                        connection.execute(text(f'ALTER TABLE {model.__tablename__} ADD COLUMN {column.name} {column.type}'))

    app.register_blueprint(gallery_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(artwork_bp)

    #FIXME: scheduler is not working yet
    #init_scheduler(app)

    return app

app = create_app()


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
