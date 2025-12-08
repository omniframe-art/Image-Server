import os

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'devices.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-2')
    GALLERY_BUCKET = os.getenv('GALLERY_BUCKET', 'ENTER YOUR BUCKET NAME HERE')
    FIRMWARE_BUCKET = os.getenv('FIRMWARE_BUCKET', 'ENTER YOUR FIRMWARE BUCKET NAME HERE')
    GALLERY_URL = os.getenv('GALLERY_URL', 'ENTER YOUR GALLERY URL HERE')
