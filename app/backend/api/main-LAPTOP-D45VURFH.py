"""
Forklift Detection System - Main API
"""

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from datetime import datetime
import json
import os
from pathlib import Path
import uuid
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from ultralytics import YOLO
import cv2

app = FastAPI(title="Forklift Detection System API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
BASE_DIR = Path(__file__).parent.parent.parent.parent
UPLOADS_DIR = BASE_DIR / "data" / "uploads"
LOGS_DIR = BASE_DIR / "data" / "forklift_logs"
FRONTEND_DIR = BASE_DIR / "app" / "frontend"
MODEL_PATH = BASE_DIR / "runs" / "train" / "forklift_detector_n" / "weights" / "best.pt"

# Ensure directories exist
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Load trained model
model = None
if MODEL_PATH.exists():
    print(f"Loading trained model from {MODEL_PATH}")
    model = YOLO(str(MODEL_PATH))
    print("Model loaded successfully!")
else:
    print(f"Warning: Trained model not found at {MODEL_PATH}")
    print("Using fallback demo mode")

DEMO_CAMERAS = [
    {"camera_id": "camera_1", "name": "Warehouse Entry", "location": "Building A", "status": "ready"},
    {"camera_id": "laptop_camera", "name": "Laptop Camera", "location": "Testing", "status": "ready"}
]

# Load events from log file
def load_events():
    log_file = LOGS_DIR / "forklift_events.json"
    if log_file.exists():
        with open(log_file, "r") as f:
            return json.load(f)
    return []

def save_events(events):
    log_file = LOGS_DIR / "forklift_events.json"
    with open(log_file, "w") as f:
        json.dump(events, f, indent=2)

# Initialize with demo events if no log exists
if not (LOGS_DIR / "forklift_events.json").exists():
    DEMO_EVENTS = [
        {"event_id": "evt_001", "timestamp": "2025-12-17T10:30:00Z", "forklift_id": "FL-001", "status": "LOADED", "confidence": 0.87},
        {"event_id": "evt_002", "timestamp": "2025-12-17T10:25:00Z", "forklift_id": "FL-002", "status": "UNLOADED", "confidence": 0.91},
    ]
    save_events(DEMO_EVENTS)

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
    return {"events": load_events()}

@app.post("/api/events")
async def create_event(forklift_id: str, status: str, confidence: float):
    """Create a new forklift detection event"""
    events = load_events()

    event = {
        "event_id": f"evt_{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now().isoformat(),
        "forklift_id": forklift_id,
        "status": status,
        "confidence": confidence
    }

    events.insert(0, event)  # Add to beginning
    save_events(events)

    return {"success": True, "event": event}

@app.post("/api/upload-video")
async def upload_video(video: UploadFile = File(...)):
    """Upload and process video for forklift detection"""

    # Save uploaded video
    video_id = uuid.uuid4().hex[:8]
    video_filename = f"video_{video_id}_{video.filename}"
    video_path = UPLOADS_DIR / video_filename

    # Save file
    with open(video_path, "wb") as f:
        content = await video.read()
        f.write(content)

    # Process video with trained YOLO model - Improved tracking
    detections = []
    forklift_tracks = {}  # Active tracks
    completed_tracks = []  # Completed passes through frame

    # Improved tracking parameters
    CONFIDENCE_THRESHOLD = 0.20
    MAX_TRACKING_DISTANCE = 200
    MAX_LOST_FRAMES = 30
    MIN_DETECTION_COUNT = 8

    if model:
        cap = cv2.VideoCapture(str(video_path))
        frame_count = 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 30

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Process every 3rd frame
            if frame_count % 3 == 0:
                results = model(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)

                current_detections = []

                for result in results:
                    boxes = result.boxes
                    for box in boxes:
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])

                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        center_x = (x1 + x2) / 2
                        center_y = (y1 + y2) / 2

                        status = "UNLOADED" if cls == 0 else "LOADED"

                        current_detections.append({
                            'center': (center_x, center_y),
                            'status': status,
                            'confidence': conf
                        })

                # Match detections to existing tracks
                matched_tracks = set()
                matched_detections = set()

                for track_id, track in list(forklift_tracks.items()):
                    best_match = None
                    best_distance = MAX_TRACKING_DISTANCE

                    for idx, detection in enumerate(current_detections):
                        if idx in matched_detections:
                            continue

                        last_x, last_y = track["last_pos"]
                        det_x, det_y = detection['center']
                        distance = ((det_x - last_x)**2 + (det_y - last_y)**2)**0.5

                        if distance < best_distance:
                            best_distance = distance
                            best_match = idx

                    if best_match is not None:
                        detection = current_detections[best_match]
                        track["confidences"].append(detection['confidence'])
                        track["last_frame"] = frame_count
                        track["last_pos"] = detection['center']

                        if detection['confidence'] > max(track["confidences"][:-1], default=0):
                            track["status"] = detection['status']

                        matched_tracks.add(track_id)
                        matched_detections.add(best_match)

                # Check for lost tracks
                for track_id in list(forklift_tracks.keys()):
                    if track_id not in matched_tracks:
                        frames_since_seen = frame_count - forklift_tracks[track_id]["last_frame"]

                        if frames_since_seen > MAX_LOST_FRAMES:
                            track = forklift_tracks.pop(track_id)
                            if len(track["confidences"]) >= MIN_DETECTION_COUNT:
                                completed_tracks.append(track)

                # Create new tracks
                for idx, detection in enumerate(current_detections):
                    if idx not in matched_detections:
                        track_id = len(forklift_tracks) + len(completed_tracks) + 1
                        forklift_tracks[track_id] = {
                            "status": detection['status'],
                            "confidences": [detection['confidence']],
                            "first_frame": frame_count,
                            "last_frame": frame_count,
                            "last_pos": detection['center'],
                            "first_time": frame_count / fps
                        }

            frame_count += 1

        # Add remaining active tracks
        for track in forklift_tracks.values():
            if len(track["confidences"]) >= MIN_DETECTION_COUNT:
                completed_tracks.append(track)

        cap.release()

    # Use completed tracks instead of all tracks
    forklift_tracks = {i+1: track for i, track in enumerate(completed_tracks)}

    # Create events for each tracked forklift
    events = load_events()
    created_events = []

    for track_id, track in forklift_tracks.items():
        avg_confidence = sum(track["confidences"]) / len(track["confidences"])

        event = {
            "event_id": f"evt_{uuid.uuid4().hex[:8]}",
            "timestamp": datetime.now().isoformat(),
            "forklift_id": f"FL-{video_id[:3].upper()}-{track_id}",
            "status": track["status"],
            "confidence": round(avg_confidence, 3),
            "source": "video_upload",
            "video_file": video_filename,
            "detection_count": len(track["confidences"])
        }

        events.insert(0, event)
        created_events.append(event)

    save_events(events)

    return {
        "success": True,
        "video_id": video_id,
        "filename": video_filename,
        "size": len(content),
        "total_forklifts_detected": len(forklift_tracks),
        "events": created_events
    }

@app.get("/app")
async def serve_frontend():
    """Serve the frontend application"""
    return FileResponse(FRONTEND_DIR / "index.html")

@app.get("/api/export/excel")
async def export_excel():
    """Export all forklift events to Excel format"""
    events = load_events()

    # Create Excel file
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Forklift Events"

    # Define headers
    headers = ["Event ID", "Timestamp", "Date", "Time", "Forklift ID", "Status", "Confidence (%)", "Source", "Video File"]

    # Style the header row
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)

    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Add data rows
    for row_num, event in enumerate(events, 2):
        timestamp = datetime.fromisoformat(event["timestamp"].replace('Z', '+00:00'))

        ws.cell(row=row_num, column=1, value=event.get("event_id", ""))
        ws.cell(row=row_num, column=2, value=event.get("timestamp", ""))
        ws.cell(row=row_num, column=3, value=timestamp.strftime("%Y-%m-%d"))
        ws.cell(row=row_num, column=4, value=timestamp.strftime("%H:%M:%S"))
        ws.cell(row=row_num, column=5, value=event.get("forklift_id", ""))
        ws.cell(row=row_num, column=6, value=event.get("status", ""))
        ws.cell(row=row_num, column=7, value=round(event.get("confidence", 0) * 100, 1))
        ws.cell(row=row_num, column=8, value=event.get("source", "camera"))
        ws.cell(row=row_num, column=9, value=event.get("video_file", ""))

        # Color code status
        status_cell = ws.cell(row=row_num, column=6)
        if event.get("status") == "LOADED":
            status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            status_cell.font = Font(color="9C0006", bold=True)
        else:
            status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            status_cell.font = Font(color="006100", bold=True)

    # Auto-adjust column widths
    for col_num in range(1, len(headers) + 1):
        column = get_column_letter(col_num)
        max_length = 0
        for cell in ws[column]:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
        ws.column_dimensions[column].width = max_length + 2

    # Add summary statistics
    summary_row = len(events) + 3
    ws.cell(row=summary_row, column=1, value="SUMMARY STATISTICS").font = Font(bold=True, size=14)

    loaded_count = sum(1 for e in events if e.get("status") == "LOADED")
    unloaded_count = sum(1 for e in events if e.get("status") == "UNLOADED")

    ws.cell(row=summary_row + 2, column=1, value="Total Events:").font = Font(bold=True)
    ws.cell(row=summary_row + 2, column=2, value=len(events))

    ws.cell(row=summary_row + 3, column=1, value="Loaded:").font = Font(bold=True)
    ws.cell(row=summary_row + 3, column=2, value=loaded_count)

    ws.cell(row=summary_row + 4, column=1, value="Unloaded:").font = Font(bold=True)
    ws.cell(row=summary_row + 4, column=2, value=unloaded_count)

    # Save to file
    export_filename = f"forklift_events_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    export_path = LOGS_DIR / export_filename
    wb.save(export_path)

    return FileResponse(
        export_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=export_filename
    )

@app.get("/api/export/csv")
async def export_csv():
    """Export all forklift events to CSV format"""
    import csv
    from io import StringIO

    events = load_events()

    # Create CSV in memory
    output = StringIO()
    writer = csv.writer(output)

    # Write header
    writer.writerow(["Event ID", "Timestamp", "Forklift ID", "Status", "Confidence", "Source", "Video File"])

    # Write data
    for event in events:
        writer.writerow([
            event.get("event_id", ""),
            event.get("timestamp", ""),
            event.get("forklift_id", ""),
            event.get("status", ""),
            event.get("confidence", 0),
            event.get("source", "camera"),
            event.get("video_file", "")
        ])

    # Save to file
    csv_filename = f"forklift_events_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    csv_path = LOGS_DIR / csv_filename

    with open(csv_path, "w", newline="") as f:
        f.write(output.getvalue())

    return FileResponse(
        csv_path,
        media_type="text/csv",
        filename=csv_filename
    )

@app.on_event("startup")
async def startup():
    print("=" * 60)
    print("Forklift Detection System API Started")
    print("Documentation: http://localhost:8000/docs")
    print("Frontend App: http://localhost:8000/app")
    print(f"Data logs: {LOGS_DIR}")
    print(f"Video uploads: {UPLOADS_DIR}")
    print("=" * 60)
