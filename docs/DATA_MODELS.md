# Data Models & Schema

## 1. Event Schema (JSON)

### Event Metadata Structure
```json
{
  "event_id": "evt_20250112_143052_cam1_fl001",
  "timestamp": "2025-01-12T14:30:52.347Z",
  "camera_id": "camera_1",
  "camera_name": "Warehouse Entry",
  "forklift_id": "FL-001",
  "forklift_id_confidence": 0.92,
  "status": "LOADED",
  "status_confidence": 0.87,
  "detection_confidence": 0.94,
  "bounding_box": {
    "x": 450,
    "y": 320,
    "width": 280,
    "height": 340,
    "normalized": false
  },
  "load_detection": {
    "method": "pallet_detector",
    "pallet_detected": true,
    "pallet_confidence": 0.89,
    "load_bbox": {
      "x": 470,
      "y": 420,
      "width": 120,
      "height": 80
    }
  },
  "ocr_results": {
    "raw_text": "FL-001",
    "detected_regions": [
      {
        "text": "FL-001",
        "confidence": 0.92,
        "bbox": [500, 350, 580, 380]
      }
    ],
    "ocr_method": "easyocr"
  },
  "tracking": {
    "track_id": 15,
    "track_duration": 8.5,
    "track_stable": true,
    "state_transition": true,
    "previous_state": "UNLOADED"
  },
  "snapshot_path": "data/events/2025-01-12/evt_20250112_143052_cam1_fl001/snapshot.jpg",
  "crop_path": "data/events/2025-01-12/evt_20250112_143052_cam1_fl001/crop.jpg",
  "clip_path": "data/events/2025-01-12/evt_20250112_143052_cam1_fl001/clip.mp4",
  "zone": {
    "zone_id": "entry_zone_1",
    "zone_name": "Main Entry",
    "zone_type": "entry_exit"
  },
  "metadata": {
    "frame_number": 4523,
    "processing_time_ms": 145,
    "model_version": "v1.2",
    "created_by": "inference_worker_1"
  },
  "review": {
    "reviewed": false,
    "reviewed_by": null,
    "reviewed_at": null,
    "correct": null,
    "corrected_status": null,
    "notes": null
  }
}
```

## 2. Database Schema (PostgreSQL)

### Table: `cameras`
```sql
CREATE TABLE cameras (
    camera_id VARCHAR(50) PRIMARY KEY,
    camera_name VARCHAR(100) NOT NULL,
    rtsp_url VARCHAR(500),
    location VARCHAR(200),
    resolution VARCHAR(20),
    fps INTEGER,
    status VARCHAR(20) DEFAULT 'active',
    zone_config JSONB,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Table: `forklifts`
```sql
CREATE TABLE forklifts (
    forklift_id VARCHAR(50) PRIMARY KEY,
    model VARCHAR(100),
    capacity_kg INTEGER,
    operator VARCHAR(100),
    status VARCHAR(20) DEFAULT 'active',
    last_seen TIMESTAMP,
    total_events INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

### Table: `events`
```sql
CREATE TABLE events (
    event_id VARCHAR(100) PRIMARY KEY,
    timestamp TIMESTAMP NOT NULL,
    camera_id VARCHAR(50) REFERENCES cameras(camera_id),
    forklift_id VARCHAR(50),
    status VARCHAR(20) NOT NULL CHECK (status IN ('LOADED', 'UNLOADED')),
    status_confidence FLOAT,
    detection_confidence FLOAT,
    forklift_id_confidence FLOAT,
    track_id INTEGER,
    track_duration FLOAT,
    previous_state VARCHAR(20),
    bbox JSONB,
    load_detection JSONB,
    ocr_results JSONB,
    snapshot_path VARCHAR(500),
    crop_path VARCHAR(500),
    clip_path VARCHAR(500),
    zone_id VARCHAR(50),
    processing_time_ms INTEGER,
    model_version VARCHAR(20),
    reviewed BOOLEAN DEFAULT FALSE,
    correct BOOLEAN,
    corrected_status VARCHAR(20),
    reviewed_by VARCHAR(100),
    reviewed_at TIMESTAMP,
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),

    INDEX idx_timestamp (timestamp DESC),
    INDEX idx_camera_id (camera_id),
    INDEX idx_forklift_id (forklift_id),
    INDEX idx_status (status),
    INDEX idx_reviewed (reviewed)
);
```

### Table: `tracking_state`
```sql
CREATE TABLE tracking_state (
    track_id INTEGER PRIMARY KEY,
    camera_id VARCHAR(50) REFERENCES cameras(camera_id),
    forklift_id VARCHAR(50),
    current_status VARCHAR(20),
    status_confidence FLOAT,
    first_seen TIMESTAMP,
    last_seen TIMESTAMP,
    frame_count INTEGER DEFAULT 0,
    bbox_last JSONB,
    last_event_id VARCHAR(100),
    last_event_created TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,

    INDEX idx_camera_track (camera_id, track_id),
    INDEX idx_active (is_active)
);
```

### Table: `knowledge_images`
```sql
CREATE TABLE knowledge_images (
    image_id VARCHAR(100) PRIMARY KEY,
    filename VARCHAR(200) NOT NULL,
    filepath VARCHAR(500) NOT NULL,
    label VARCHAR(20) NOT NULL CHECK (label IN ('loaded', 'unloaded', 'unknown', 'difficult')),
    source VARCHAR(50) NOT NULL, -- 'auto', 'manual', 'reviewed'
    confidence FLOAT,
    forklift_id VARCHAR(50),
    event_id VARCHAR(100) REFERENCES events(event_id),
    camera_id VARCHAR(50),
    captured_at TIMESTAMP,
    added_at TIMESTAMP DEFAULT NOW(),
    reviewed BOOLEAN DEFAULT FALSE,
    notes TEXT,

    INDEX idx_label (label),
    INDEX idx_source (source),
    INDEX idx_forklift (forklift_id)
);
```

### Table: `model_versions`
```sql
CREATE TABLE model_versions (
    model_id SERIAL PRIMARY KEY,
    model_name VARCHAR(100) NOT NULL,
    version VARCHAR(20) NOT NULL,
    model_path VARCHAR(500),
    model_type VARCHAR(50),
    metrics JSONB,
    training_date DATE,
    training_images INTEGER,
    is_active BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(model_name, version)
);
```

## 3. CSV Export Format

### Events Export
```csv
event_id,timestamp,camera_id,camera_name,forklift_id,status,status_confidence,detection_confidence,forklift_id_confidence,track_id,track_duration,previous_state,snapshot_path,reviewed,correct,corrected_status,notes
evt_20250112_143052_cam1_fl001,2025-01-12T14:30:52.347Z,camera_1,Warehouse Entry,FL-001,LOADED,0.87,0.94,0.92,15,8.5,UNLOADED,data/events/2025-01-12/evt_20250112_143052_cam1_fl001/snapshot.jpg,false,,,
evt_20250112_143105_cam1_fl002,2025-01-12T14:31:05.123Z,camera_1,Warehouse Entry,FL-002,UNLOADED,0.91,0.96,0.88,16,12.3,LOADED,data/events/2025-01-12/evt_20250112_143105_cam1_fl002/snapshot.jpg,true,true,,
```

### Knowledge Dataset Export
```csv
image_id,filename,filepath,label,source,confidence,forklift_id,event_id,camera_id,captured_at,reviewed,notes
img_001,FL-001_20250112_143052.jpg,data/knowledge/loaded/FL-001_20250112_143052.jpg,loaded,auto,0.87,FL-001,evt_20250112_143052_cam1_fl001,camera_1,2025-01-12T14:30:52.347Z,true,
img_002,FL-002_20250112_143105.jpg,data/knowledge/unloaded/FL-002_20250112_143105.jpg,unloaded,reviewed,0.91,FL-002,evt_20250112_143105_cam1_fl002,camera_1,2025-01-12T14:31:05.123Z,true,Manually verified
```

## 4. API Response Models (Pydantic)

### Event Response
```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any

class BoundingBox(BaseModel):
    x: int
    y: int
    width: int
    height: int
    normalized: bool = False

class LoadDetection(BaseModel):
    method: str
    pallet_detected: bool
    pallet_confidence: float
    load_bbox: Optional[BoundingBox] = None

class OCRResult(BaseModel):
    raw_text: str
    detected_regions: list[Dict[str, Any]]
    ocr_method: str

class Tracking(BaseModel):
    track_id: int
    track_duration: float
    track_stable: bool
    state_transition: bool
    previous_state: Optional[str] = None

class Review(BaseModel):
    reviewed: bool = False
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    correct: Optional[bool] = None
    corrected_status: Optional[str] = None
    notes: Optional[str] = None

class EventResponse(BaseModel):
    event_id: str
    timestamp: datetime
    camera_id: str
    camera_name: str
    forklift_id: str
    forklift_id_confidence: float
    status: str  # LOADED | UNLOADED
    status_confidence: float
    detection_confidence: float
    bounding_box: BoundingBox
    load_detection: LoadDetection
    ocr_results: OCRResult
    tracking: Tracking
    snapshot_path: str
    crop_path: str
    clip_path: Optional[str] = None
    zone: Optional[Dict[str, str]] = None
    metadata: Dict[str, Any]
    review: Review

class EventListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    events: list[EventResponse]
```

## 5. WebSocket Message Format

### Detection Update (Real-time)
```json
{
  "type": "detection",
  "timestamp": "2025-01-12T14:30:52.347Z",
  "camera_id": "camera_1",
  "detections": [
    {
      "track_id": 15,
      "forklift_id": "FL-001",
      "status": "LOADED",
      "bbox": {"x": 450, "y": 320, "width": 280, "height": 340},
      "confidence": 0.94
    }
  ]
}
```

### Event Created
```json
{
  "type": "event_created",
  "event": {
    "event_id": "evt_20250112_143052_cam1_fl001",
    "timestamp": "2025-01-12T14:30:52.347Z",
    "camera_id": "camera_1",
    "forklift_id": "FL-001",
    "status": "LOADED",
    "status_confidence": 0.87
  }
}
```

## 6. Configuration File Formats

### cameras.yaml
```yaml
cameras:
  - camera_id: camera_1
    name: Warehouse Entry
    rtsp_url: rtsp://192.168.1.100:554/stream1
    location: Building A - Entry Gate
    resolution: 1920x1080
    fps: 25
    zones:
      - zone_id: entry_zone_1
        name: Main Entry
        type: entry_exit
        polygon: [[100, 200], [500, 200], [500, 800], [100, 800]]

  - camera_id: camera_2
    name: Loading Dock
    rtsp_url: rtsp://192.168.1.101:554/stream1
    location: Building A - Loading Dock
    resolution: 1920x1080
    fps: 25
```

### thresholds.yaml
```yaml
detection:
  forklift_confidence: 0.6
  min_bbox_area: 5000
  max_bbox_area: 500000

classification:
  loaded_confidence: 0.7
  unloaded_confidence: 0.7
  pallet_detection_confidence: 0.6
  frames_to_stabilize: 5

ocr:
  min_confidence: 0.6
  frames_to_stabilize: 10
  pattern_regex: "^[A-Z]{2,4}-\\d{2,4}$"

tracking:
  max_age: 30  # frames
  min_hits: 3
  iou_threshold: 0.3

event_creation:
  cooldown_seconds: 30
  min_track_duration: 3.0
  require_state_transition: true
```
