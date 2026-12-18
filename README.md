# OmniFrame Image Server

Flask service and small web UI for uploading art, processing it for e‑paper frames, pushing binaries to S3, managing device queues, and tracking device voltages/firmware.

## What’s inside
- Flask app with blueprints for dashboard (`/`), gallery (`/gallery`), artwork upload (`/artwork`), and waveform editor (`/waveform-editor`).
- SQLite via SQLAlchemy (`src/devices.db`) with models for artists, artworks, devices, and voltage history.
- Image pipeline that crops/adjusts images, quantizes to 16 shades, and compresses to 1600x1200 (or rotated) `.bin` files for S3.
- Device APIs for queues, sync, voltage logging, and firmware version checks.
- Helper scripts for firmware uploads, image uploads, and remote server updates.

## Quick start
1. Prereqs: Python 3.10+, pip, AWS credentials with S3 access.
2. Install deps (venv recommended):
   ```bash
   pip install flask flask-cors flask-sqlalchemy flask-apscheduler boto3 pillow numpy paramiko
   ```
3. Set env vars:
   - `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
   - `AWS_REGION` (default `us-east-2`)
   - `GALLERY_BUCKET`, `FIRMWARE_BUCKET`
   - `GALLERY_URL` (base URL for served gallery assets)
4. Run the server:
   ```bash
   python src/app.py
   ```
   First start will create/upgrade `src/devices.db`.

## Key endpoints (high level)
- Device: `POST /connect`, `GET /get-devices`, `GET /get-device/<serial_number>`
- Queues: `POST /add-image/<serial>/<name>/<index>`, `POST /add-next`, `POST /add-last`, `POST /remove-from-queue/<serial>/<index>`, `GET /get-image-que/<serial>`
- Sync: `POST /sync` (voltage + queue response), `GET /check-updates/<serial>`
- Firmware: `GET /check-version/<serial>`
- Voltage: `GET /voltage-history/<serial_number>?resolution=1h|1d|1w|max`
- Gallery/Artwork UI + APIs under `/gallery` and `/artwork`
- Waveform: `GET /get-waveform`, `POST /set-waveform`

## Frontend
- Templates in `src/templates/` with JS/CSS in `src/static/`.
- Dashboard shows device queue, voltage chart, and device list.
- Gallery page lists artworks; Upload page handles adjustments/cropping before save.
- Waveform editor writes a 16x30 matrix to `waveform.bin`.

## Scripts
- `scripts/firmware_upload.py`: bumps `scripts/firmware/version.txt` and uploads firmware + version to S3.
- `scripts/image_upload.py`: quick S3 image upload example.
- `scripts/update_server.py`: sync local `test-server` to your EC2 instance over SSH and restart. Set `EC2_HOST`, `EC2_USER` and `EC2_KEY_FILE` as environment variables first.

## Notes
- Buckets/URLs default to placeholders in `src/config.py`—set them before use.
- APScheduler wiring exists but is disabled in `src/app.py` (`init_scheduler` is commented).
- Image compression assumes 1600x1200 frames; rotates if needed for vertical images.