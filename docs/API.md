# API Documentation

## Base URL
```
http://localhost:8000/api
```

## Authentication
All API endpoints are protected with API key authentication (header: `X-API-Key`).
For MVP, authentication can be optional.

---

## 1. Camera & Streaming Endpoints

### GET `/api/cameras`
Get list of all cameras.

**Response:**
```json
{
  "cameras": [
    {
      "camera_id": "camera_1",
      "name": "Warehouse Entry",
      "location": "Building A - Entry Gate",
      "status": "active",
      "resolution": "1920x1080",
      "fps": 25,
      "stream_url": "/api/stream/camera_1"
    }
  ]
}
```

### GET `/api/stream/{camera_id}`
Get HLS stream manifest for a camera.

**Response:**
```
#EXTM3U
#EXT-X-VERSION:3
#EXT-X-TARGETDURATION:2
#EXT-X-MEDIA-SEQUENCE:1234
#EXTINF:2.0,
segment_001234.ts
#EXTINF:2.0,
segment_001235.ts
```

**Alternative (MJPEG):**
```
/api/stream/{camera_id}/mjpeg
```
Returns continuous MJPEG stream (multipart/x-mixed-replace).

### GET `/api/stream/{camera_id}/snapshot`
Get current frame snapshot.

**Response:** Image (JPEG)

---

## 2. Event Endpoints

### GET `/api/events`
Get paginated list of events with filtering.

**Query Parameters:**
- `page` (int, default: 1)
- `page_size` (int, default: 50, max: 200)
- `camera_id` (string, optional)
- `forklift_id` (string, optional)
- `status` (enum: LOADED | UNLOADED, optional)
- `start_date` (ISO 8601 datetime, optional)
- `end_date` (ISO 8601 datetime, optional)
- `reviewed` (bool, optional)
- `correct` (bool, optional)
- `sort_by` (enum: timestamp | confidence, default: timestamp)
- `sort_order` (enum: asc | desc, default: desc)

**Response:**
```json
{
  "total": 1523,
  "page": 1,
  "page_size": 50,
  "total_pages": 31,
  "events": [
    {
      "event_id": "evt_20250112_143052_cam1_fl001",
      "timestamp": "2025-01-12T14:30:52.347Z",
      "camera_id": "camera_1",
      "camera_name": "Warehouse Entry",
      "forklift_id": "FL-001",
      "status": "LOADED",
      "status_confidence": 0.87,
      "detection_confidence": 0.94,
      "snapshot_path": "/api/events/evt_20250112_143052_cam1_fl001/snapshot",
      "reviewed": false
    }
  ]
}
```

### GET `/api/events/{event_id}`
Get detailed event information.

**Response:**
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
    "height": 340
  },
  "load_detection": {
    "method": "pallet_detector",
    "pallet_detected": true,
    "pallet_confidence": 0.89
  },
  "tracking": {
    "track_id": 15,
    "track_duration": 8.5,
    "previous_state": "UNLOADED"
  },
  "snapshot_path": "/api/events/evt_20250112_143052_cam1_fl001/snapshot",
  "crop_path": "/api/events/evt_20250112_143052_cam1_fl001/crop",
  "review": {
    "reviewed": false,
    "correct": null,
    "corrected_status": null,
    "notes": null
  }
}
```

### GET `/api/events/{event_id}/snapshot`
Get event snapshot image.

**Response:** Image (JPEG)

### GET `/api/events/{event_id}/crop`
Get forklift crop image.

**Response:** Image (JPEG)

### GET `/api/events/{event_id}/clip`
Get video clip (if available).

**Response:** Video (MP4)

### POST `/api/events/{event_id}/label`
Label an event (mark as correct/incorrect, update status).

**Request Body:**
```json
{
  "correct": false,
  "corrected_status": "UNLOADED",
  "notes": "Load not visible, forklift was actually empty",
  "move_to_knowledge": true,
  "knowledge_label": "unloaded"
}
```

**Response:**
```json
{
  "success": true,
  "event_id": "evt_20250112_143052_cam1_fl001",
  "reviewed": true,
  "knowledge_image_id": "img_12345"
}
```

### POST `/api/events/{event_id}/flag`
Flag an event for review.

**Request Body:**
```json
{
  "reason": "uncertain",
  "notes": "Partial load, difficult to classify"
}
```

### DELETE `/api/events/{event_id}`
Delete an event (soft delete).

**Response:**
```json
{
  "success": true,
  "message": "Event deleted"
}
```

---

## 3. Knowledge Base Endpoints

### GET `/api/knowledge/stats`
Get knowledge base statistics.

**Response:**
```json
{
  "total_images": 3542,
  "loaded": 1823,
  "unloaded": 1456,
  "unknown": 187,
  "difficult": 76,
  "by_source": {
    "auto": 3120,
    "manual": 245,
    "reviewed": 177
  },
  "by_forklift": {
    "FL-001": 456,
    "FL-002": 389,
    "UNKNOWN": 234
  },
  "last_updated": "2025-01-12T14:30:52.347Z"
}
```

### GET `/api/knowledge/images`
Get paginated list of knowledge base images.

**Query Parameters:**
- `page` (int)
- `page_size` (int)
- `label` (enum: loaded | unloaded | unknown | difficult)
- `source` (enum: auto | manual | reviewed)
- `forklift_id` (string)
- `reviewed` (bool)

**Response:**
```json
{
  "total": 3542,
  "page": 1,
  "page_size": 50,
  "images": [
    {
      "image_id": "img_001",
      "filename": "FL-001_20250112_143052.jpg",
      "label": "loaded",
      "source": "auto",
      "confidence": 0.87,
      "forklift_id": "FL-001",
      "event_id": "evt_20250112_143052_cam1_fl001",
      "captured_at": "2025-01-12T14:30:52.347Z",
      "thumbnail_url": "/api/knowledge/images/img_001/thumbnail",
      "image_url": "/api/knowledge/images/img_001"
    }
  ]
}
```

### GET `/api/knowledge/images/{image_id}`
Get knowledge base image.

**Response:** Image (JPEG)

### GET `/api/knowledge/images/{image_id}/thumbnail`
Get thumbnail.

**Response:** Image (JPEG, 256x256)

### POST `/api/knowledge/upload`
Upload image to knowledge base.

**Request:** multipart/form-data
```
file: <image_file>
label: "loaded" | "unloaded" | "unknown" | "difficult"
forklift_id: "FL-001" (optional)
notes: "Manual upload from operator" (optional)
```

**Response:**
```json
{
  "success": true,
  "image_id": "img_12346",
  "filepath": "data/knowledge/loaded/manual_upload_20250112_143052.jpg"
}
```

### PUT `/api/knowledge/images/{image_id}`
Update image metadata (relabel).

**Request Body:**
```json
{
  "label": "unloaded",
  "notes": "Corrected after review"
}
```

### POST `/api/knowledge/export`
Export knowledge dataset as ZIP.

**Query Parameters:**
- `label` (optional, filter by label)
- `format` (enum: zip | csv, default: zip)

**Response:** ZIP file or CSV

---

## 4. Analytics Endpoints

### GET `/api/analytics/summary`
Get overall system statistics.

**Query Parameters:**
- `start_date` (ISO 8601)
- `end_date` (ISO 8601)

**Response:**
```json
{
  "date_range": {
    "start": "2025-01-01T00:00:00Z",
    "end": "2025-01-12T23:59:59Z"
  },
  "total_events": 15234,
  "by_status": {
    "LOADED": 8123,
    "UNLOADED": 7111
  },
  "by_forklift": {
    "FL-001": 2345,
    "FL-002": 1987,
    "UNKNOWN": 234
  },
  "by_camera": {
    "camera_1": 9876,
    "camera_2": 5358
  },
  "accuracy_metrics": {
    "reviewed_events": 523,
    "correct_predictions": 498,
    "accuracy": 0.952
  },
  "avg_confidence": {
    "status": 0.86,
    "forklift_id": 0.91
  }
}
```

### GET `/api/analytics/timeline`
Get event timeline (hourly/daily aggregation).

**Query Parameters:**
- `start_date` (ISO 8601)
- `end_date` (ISO 8601)
- `interval` (enum: hour | day, default: hour)
- `camera_id` (optional)
- `forklift_id` (optional)

**Response:**
```json
{
  "interval": "hour",
  "data": [
    {
      "timestamp": "2025-01-12T14:00:00Z",
      "total_events": 45,
      "loaded": 28,
      "unloaded": 17
    }
  ]
}
```

### GET `/api/analytics/heatmap`
Get spatial heatmap data for detections.

**Query Parameters:**
- `camera_id` (required)
- `start_date` (optional)
- `end_date` (optional)

**Response:**
```json
{
  "camera_id": "camera_1",
  "resolution": {"width": 1920, "height": 1080},
  "grid_size": 20,
  "heatmap": [
    [0, 2, 5, 12, ...],
    [1, 4, 8, 15, ...],
    ...
  ]
}
```

---

## 5. Configuration Endpoints

### GET `/api/config/thresholds`
Get current detection thresholds.

**Response:**
```json
{
  "detection": {
    "forklift_confidence": 0.6,
    "min_bbox_area": 5000
  },
  "classification": {
    "loaded_confidence": 0.7,
    "unloaded_confidence": 0.7
  }
}
```

### PUT `/api/config/thresholds`
Update detection thresholds (requires admin).

**Request Body:**
```json
{
  "classification": {
    "loaded_confidence": 0.75
  }
}
```

### GET `/api/config/zones/{camera_id}`
Get detection zones for a camera.

### PUT `/api/config/zones/{camera_id}`
Update detection zones.

---

## 6. System Endpoints

### GET `/api/health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-01-12T14:30:52.347Z",
  "services": {
    "api": "healthy",
    "database": "healthy",
    "inference_worker": "healthy",
    "stream_ingest": "healthy"
  },
  "cameras": {
    "camera_1": "connected",
    "camera_2": "connected"
  }
}
```

### GET `/api/system/metrics`
Get system performance metrics.

**Response:**
```json
{
  "inference": {
    "fps": 9.8,
    "avg_latency_ms": 145,
    "queue_size": 3
  },
  "cameras": {
    "camera_1": {
      "fps": 24.5,
      "dropped_frames": 12
    }
  },
  "storage": {
    "events_count": 15234,
    "total_size_gb": 23.4,
    "available_space_gb": 456.7
  }
}
```

---

## 7. WebSocket API

### WS `/api/ws/live`
Real-time detection updates.

**Client → Server (Subscribe):**
```json
{
  "action": "subscribe",
  "camera_id": "camera_1"
}
```

**Server → Client (Detection Update):**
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

**Server → Client (Event Created):**
```json
{
  "type": "event_created",
  "event": {
    "event_id": "evt_20250112_143052_cam1_fl001",
    "forklift_id": "FL-001",
    "status": "LOADED",
    "camera_id": "camera_1"
  }
}
```

**Client → Server (Unsubscribe):**
```json
{
  "action": "unsubscribe",
  "camera_id": "camera_1"
}
```

---

## Error Responses

All endpoints return errors in this format:

```json
{
  "error": {
    "code": "EVENT_NOT_FOUND",
    "message": "Event with ID evt_xyz not found",
    "details": {}
  }
}
```

**Common Error Codes:**
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `500` - Internal Server Error
- `503` - Service Unavailable
