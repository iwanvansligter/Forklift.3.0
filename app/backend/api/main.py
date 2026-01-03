"""
Forklift Detection System - Main API
"""

from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from datetime import datetime
from pathlib import Path
import shutil
import uuid
from ultralytics import YOLO
import cv2
import numpy as np
import io
import csv

# Paths
BASE_DIR = Path(__file__).parent.parent.parent.parent
FRONTEND_DIR = BASE_DIR / "app" / "frontend"
UPLOAD_DIR = BASE_DIR / "data" / "uploads"
MODEL_PATH = BASE_DIR / "runs" / "train" / "forklift_detector_n" / "weights" / "best.pt"

# Ensure upload directory exists
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Load model
print(f"Loading model from: {MODEL_PATH}")
model = YOLO(str(MODEL_PATH))
print("Model loaded successfully!")

# Create FastAPI app
app = FastAPI(title="Forklift Detection System API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DEMO_CAMERAS = [
    {"camera_id": "camera_1", "name": "Warehouse Entry", "location": "Building A", "status": "ready"},
    {"camera_id": "laptop_camera", "name": "Laptop Camera", "location": "Testing", "status": "ready"}
]

# Store processed events in memory
PROCESSED_EVENTS = []

@app.get("/")
async def root():
    return {"message": "Forklift Detection API", "version": "2.0.0", "docs": "/docs"}

@app.get("/api/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/api/cameras")
async def cameras():
    return {"cameras": DEMO_CAMERAS}

@app.get("/api/events")
async def events():
    return {"events": PROCESSED_EVENTS}

@app.get("/app", response_class=HTMLResponse)
async def serve_frontend():
    """Serve the frontend HTML"""
    html_path = FRONTEND_DIR / "index.html"
    with open(html_path, 'r', encoding='utf-8') as f:
        return f.read()

@app.post("/api/upload-video")
async def upload_video(file: UploadFile = File(...)):
    """Upload and process a video file"""
    try:
        # Save uploaded file
        file_id = str(uuid.uuid4())[:8]
        file_extension = Path(file.filename).suffix
        save_path = UPLOAD_DIR / f"video_{file_id}_{file.filename}"

        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Process video with model
        cap = cv2.VideoCapture(str(save_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        # Track forklifts
        tracks = {}
        track_id_counter = 0
        completed_passes = []

        CONFIDENCE_THRESHOLD = 0.20
        MAX_TRACKING_DISTANCE = 200
        MAX_LOST_FRAMES = 30
        MIN_DETECTION_COUNT = 8

        frame_num = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Run detection
            results = model(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)

            # Get detections
            detections = []
            for result in results:
                boxes = result.boxes
                for box in boxes:
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    cls = int(box.cls[0])
                    conf = float(box.conf[0])

                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2

                    detections.append({
                        'bbox': (x1, y1, x2, y2),
                        'center': (center_x, center_y),
                        'class': cls,
                        'confidence': conf
                    })

            # Update tracks
            matched_track_ids = set()

            for detection in detections:
                det_center = detection['center']
                best_match = None
                best_distance = float('inf')

                for track_id, track_data in tracks.items():
                    if track_data['lost_frames'] > MAX_LOST_FRAMES:
                        continue

                    track_center = track_data['last_center']
                    distance = np.sqrt((det_center[0] - track_center[0])**2 +
                                     (det_center[1] - track_center[1])**2)

                    if distance < best_distance and distance < MAX_TRACKING_DISTANCE:
                        best_distance = distance
                        best_match = track_id

                if best_match is not None:
                    tracks[best_match]['last_center'] = det_center
                    tracks[best_match]['lost_frames'] = 0
                    tracks[best_match]['detection_count'] += 1
                    tracks[best_match]['last_frame'] = frame_num
                    tracks[best_match]['class_votes'].append(detection['class'])
                    tracks[best_match]['confidences'].append(detection['confidence'])
                    matched_track_ids.add(best_match)
                else:
                    tracks[track_id_counter] = {
                        'last_center': det_center,
                        'lost_frames': 0,
                        'detection_count': 1,
                        'first_frame': frame_num,
                        'last_frame': frame_num,
                        'class_votes': [detection['class']],
                        'confidences': [detection['confidence']]
                    }
                    track_id_counter += 1

            # Increment lost frames
            for track_id in tracks:
                if track_id not in matched_track_ids:
                    tracks[track_id]['lost_frames'] += 1

            # Clean up old tracks
            to_remove = []
            for track_id, track_data in tracks.items():
                if track_data['lost_frames'] > MAX_LOST_FRAMES:
                    if track_data['detection_count'] >= MIN_DETECTION_COUNT:
                        # Determine final class by majority vote
                        final_class = max(set(track_data['class_votes']),
                                        key=track_data['class_votes'].count)
                        avg_conf = np.mean(track_data['confidences'])

                        # Count votes
                        class_0_count = track_data['class_votes'].count(0)
                        class_1_count = track_data['class_votes'].count(1)
                        print(f"Track completed: Class votes - UNLOADED(0):{class_0_count}, LOADED(1):{class_1_count}, Final:{final_class}, Conf:{avg_conf:.2f}")

                        # NOTE: Model classes are inverted - class 0 is actually LOADED, class 1 is UNLOADED
                        completed_passes.append({
                            'forklift_id': f"FL-{len(completed_passes) + 1:03d}",
                            'status': 'UNLOADED' if final_class == 1 else 'LOADED',
                            'confidence': float(avg_conf),
                            'timestamp': datetime.now().isoformat(),
                            'first_seen': float(track_data['first_frame'] / fps),
                            'duration': float((track_data['last_frame'] - track_data['first_frame']) / fps)
                        })

                    to_remove.append(track_id)

            for track_id in to_remove:
                del tracks[track_id]

            frame_num += 1

        cap.release()

        # Process remaining tracks
        for track_id, track_data in tracks.items():
            if track_data['detection_count'] >= MIN_DETECTION_COUNT:
                final_class = max(set(track_data['class_votes']),
                                key=track_data['class_votes'].count)
                avg_conf = np.mean(track_data['confidences'])

                # Count votes
                class_0_count = track_data['class_votes'].count(0)
                class_1_count = track_data['class_votes'].count(1)
                print(f"Remaining track: Class votes - UNLOADED(0):{class_0_count}, LOADED(1):{class_1_count}, Final:{final_class}, Conf:{avg_conf:.2f}")

                # NOTE: Model classes are inverted - class 0 is actually LOADED, class 1 is UNLOADED
                completed_passes.append({
                    'forklift_id': f"FL-{len(completed_passes) + 1:03d}",
                    'status': 'UNLOADED' if final_class == 1 else 'LOADED',
                    'confidence': float(avg_conf),
                    'timestamp': datetime.now().isoformat(),
                    'first_seen': float(track_data['first_frame'] / fps),
                    'duration': float((track_data['last_frame'] - track_data['first_frame']) / fps)
                })

        # Store events globally so /api/events can return them
        global PROCESSED_EVENTS
        PROCESSED_EVENTS = completed_passes

        # Debug logging
        print(f"\n=== Video Processing Complete ===")
        print(f"Total tracks detected: {len(completed_passes)}")
        for i, pass_data in enumerate(completed_passes, 1):
            print(f"Track {i}: {pass_data['status']} (conf: {pass_data['confidence']:.2f}, duration: {pass_data['duration']:.1f}s)")
        print(f"================================\n")

        return {
            'success': True,
            'filename': file.filename,
            'file_id': file_id,
            'total_passes': len(completed_passes),
            'events': completed_passes,
            'loaded_count': sum(1 for p in completed_passes if p['status'] == 'LOADED'),
            'unloaded_count': sum(1 for p in completed_passes if p['status'] == 'UNLOADED')
        }

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={'success': False, 'error': str(e)}
        )

@app.get("/api/export/csv")
async def export_csv():
    """Export events as CSV"""
    if not PROCESSED_EVENTS:
        return JSONResponse(
            status_code=404,
            content={'error': 'No events to export'}
        )

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow(['Forklift ID', 'Status', 'Confidence (%)', 'Timestamp', 'First Seen (s)', 'Duration (s)'])

    # Write events
    for event in PROCESSED_EVENTS:
        writer.writerow([
            event['forklift_id'],
            event['status'],
            f"{event['confidence'] * 100:.1f}",
            event['timestamp'],
            f"{event['first_seen']:.1f}",
            f"{event['duration']:.1f}"
        ])

    # Get CSV content
    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=forklift_detections_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
    )

@app.get("/api/export/excel")
async def export_excel():
    """Export events as Excel (using CSV for simplicity)"""
    # For now, just return CSV with .xls extension
    # In production, you'd use openpyxl or xlsxwriter
    return await export_csv()

@app.on_event("startup")
async def startup():
    print("=" * 60)
    print("Forklift Detection System API Started")
    print("Web Interface: http://localhost:8000/app")
    print("Documentation: http://localhost:8000/docs")
    print("=" * 60)
