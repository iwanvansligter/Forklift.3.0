# Event Deduplication & Creation Logic

## Problem Statement

A forklift may remain in the camera's field of view for extended periods (seconds to minutes). Without deduplication:
- **Issue**: System creates hundreds/thousands of duplicate events for the same forklift
- **Goal**: Create exactly ONE event per meaningful state transition

---

## Core Principles

1. **State Transition Events Only**
   - Event created when forklift transitions from UNLOADED → LOADED or LOADED → UNLOADED
   - No event for continuous presence in same state

2. **Minimum Track Duration**
   - Track must exist for minimum duration (e.g., 3 seconds) before event creation
   - Prevents false positives from brief detections

3. **Cooldown Period**
   - After event creation, no new event for same forklift for N seconds (e.g., 30s)
   - Prevents rapid oscillation due to classification noise

4. **Stable State Requirement**
   - Status must be stable (consistent across multiple frames) before transition is considered valid
   - Uses sliding window buffer (last 5 frames)

---

## Event Creation Conditions

Event is created if **ALL** of the following are true:

```python
def should_create_event(track_state, config):
    """
    Determine if an event should be created.

    Args:
        track_state: TrackState object
        config: Configuration with thresholds

    Returns:
        bool: True if event should be created
    """
    # 1. Forklift ID must be identified (not UNKNOWN)
    if track_state.forklift_id is None or track_state.forklift_id == 'UNKNOWN':
        return False

    # 2. Current status must be determined
    if track_state.current_status is None:
        return False

    # 3. Status confidence must be above threshold
    if track_state.status_confidence < config.min_status_confidence:
        return False

    # 4. Track must have existed for minimum duration
    track_duration = (track_state.last_seen - track_state.first_seen).total_seconds()
    if track_duration < config.min_track_duration:
        return False

    # 5. Cooldown period must have elapsed since last event
    if track_state.last_event_created is not None:
        time_since_last_event = (track_state.last_seen - track_state.last_event_created).total_seconds()
        if time_since_last_event < config.cooldown_seconds:
            return False

    # 6. State transition must have occurred (if required)
    if config.require_state_transition:
        if not track_state.has_state_transition():
            return False

    return True
```

---

## State Transition Detection

```python
class TrackState:
    def __init__(self, track_id):
        self.track_id = track_id
        self.forklift_id = None
        self.current_status = None
        self.previous_status = None  # Status when last event was created
        self.status_confidence = 0.0
        self.first_seen = None
        self.last_seen = None
        self.last_event_created = None
        self.status_buffer = []  # Last N status predictions

    def has_state_transition(self):
        """
        Check if state has transitioned since last event.

        Returns:
            bool: True if status changed
        """
        if self.previous_status is None:
            # First event for this track
            return True

        if self.current_status != self.previous_status:
            # Status changed
            return True

        return False

    def get_stable_status(self):
        """
        Get stable status from buffer.

        Returns:
            Tuple[str, float]: (status, confidence) or (None, 0.0)
        """
        if len(self.status_buffer) < 3:
            return None, 0.0

        # Get last 5 predictions
        recent = self.status_buffer[-5:]

        # Count occurrences
        statuses = [s for s, _ in recent]
        most_common = max(set(statuses), key=statuses.count)
        count = statuses.count(most_common)

        # Require at least 3/5 agreement
        if count >= 3:
            # Calculate average confidence for this status
            confidences = [c for s, c in recent if s == most_common]
            avg_confidence = np.mean(confidences)
            return most_common, avg_confidence

        return None, 0.0
```

---

## Event Creation Flow

```
Frame Processing
     ↓
Detection & Tracking
     ↓
Classification (LOADED/UNLOADED)
     ↓
Update TrackState.status_buffer
     ↓
Get Stable Status
     ↓
     ├── No Stable Status → Continue
     │
     ├── Status Unchanged → Continue
     │
     └── Status Changed
          ↓
     Check Event Conditions
          ↓
          ├── Conditions Not Met → Continue
          │
          └── Conditions Met
               ↓
          Create Event
               ↓
          Save Snapshot & Metadata
               ↓
          Update last_event_created
               ↓
          Update previous_status
               ↓
          Notify WebSocket Clients
```

---

## Event Engine Implementation

```python
import uuid
from datetime import datetime, timedelta
from pathlib import Path
import cv2
import json

class EventEngine:
    def __init__(self, config, database, storage):
        self.config = config
        self.db = database
        self.storage = storage
        self.track_states = {}  # track_id -> TrackState

    def process_detections(self, camera_id, frame, detections, timestamp):
        """
        Process detections and create events if needed.

        Args:
            camera_id: str
            frame: numpy array
            detections: List of detection results from inference pipeline
            timestamp: datetime

        Returns:
            List of created events
        """
        created_events = []

        for detection in detections:
            track_id = detection['track_id']

            # Get or create track state
            if track_id not in self.track_states:
                self.track_states[track_id] = TrackState(track_id)
                self.track_states[track_id].first_seen = timestamp

            state = self.track_states[track_id]
            state.last_seen = timestamp
            state.forklift_id = detection['forklift_id']

            # Update status buffer
            if detection['status'] is not None:
                state.status_buffer.append((
                    detection['status'],
                    detection['status_confidence']
                ))

                # Get stable status
                stable_status, confidence = state.get_stable_status()

                if stable_status:
                    # Check for state transition
                    if stable_status != state.current_status:
                        state.previous_status = state.current_status
                        state.current_status = stable_status
                        state.status_confidence = confidence

                    # Check if event should be created
                    if self.should_create_event(state):
                        event = self.create_event(
                            camera_id=camera_id,
                            frame=frame,
                            detection=detection,
                            state=state,
                            timestamp=timestamp
                        )
                        created_events.append(event)

                        # Update state
                        state.last_event_created = timestamp

        # Cleanup old tracks
        self.cleanup_tracks(timestamp)

        return created_events

    def should_create_event(self, state):
        """Check if event should be created (see logic above)."""
        if state.forklift_id is None or state.forklift_id == 'UNKNOWN':
            return False

        if state.current_status is None:
            return False

        if state.status_confidence < self.config.min_status_confidence:
            return False

        track_duration = (state.last_seen - state.first_seen).total_seconds()
        if track_duration < self.config.min_track_duration:
            return False

        if state.last_event_created is not None:
            time_since_last = (state.last_seen - state.last_event_created).total_seconds()
            if time_since_last < self.config.cooldown_seconds:
                return False

        if self.config.require_state_transition:
            if not state.has_state_transition():
                return False

        return True

    def create_event(self, camera_id, frame, detection, state, timestamp):
        """
        Create and save event.

        Args:
            camera_id: str
            frame: numpy array
            detection: Detection dict
            state: TrackState
            timestamp: datetime

        Returns:
            Event dict
        """
        # Generate event ID
        event_id = self.generate_event_id(camera_id, state.forklift_id, timestamp)

        # Create event directory
        date_str = timestamp.strftime('%Y-%m-%d')
        event_dir = Path(self.storage.events_dir) / date_str / event_id
        event_dir.mkdir(parents=True, exist_ok=True)

        # Save snapshot
        snapshot_path = event_dir / 'snapshot.jpg'
        cv2.imwrite(str(snapshot_path), frame)

        # Save crop
        crop = self.extract_crop(frame, detection['bbox'])
        crop_path = event_dir / 'crop.jpg'
        cv2.imwrite(str(crop_path), crop)

        # Optional: Save video clip (5 seconds before event)
        clip_path = None
        if self.config.save_clips:
            clip_path = event_dir / 'clip.mp4'
            # Implementation depends on frame buffer

        # Build event metadata
        event = {
            'event_id': event_id,
            'timestamp': timestamp.isoformat(),
            'camera_id': camera_id,
            'camera_name': self.get_camera_name(camera_id),
            'forklift_id': state.forklift_id,
            'forklift_id_confidence': detection.get('forklift_id_confidence', 0.0),
            'status': state.current_status,
            'status_confidence': state.status_confidence,
            'detection_confidence': detection['detection_confidence'],
            'bounding_box': {
                'x': detection['bbox'][0],
                'y': detection['bbox'][1],
                'width': detection['bbox'][2],
                'height': detection['bbox'][3],
                'normalized': False
            },
            'load_detection': detection.get('load_detection', {}),
            'ocr_results': detection.get('ocr_results', {}),
            'tracking': {
                'track_id': state.track_id,
                'track_duration': detection['track_duration'],
                'track_stable': True,
                'state_transition': True,
                'previous_state': state.previous_status
            },
            'snapshot_path': str(snapshot_path),
            'crop_path': str(crop_path),
            'clip_path': str(clip_path) if clip_path else None,
            'metadata': {
                'frame_number': detection.get('frame_number', 0),
                'processing_time_ms': detection.get('processing_time_ms', 0),
                'model_version': self.config.model_version,
                'created_by': 'inference_worker'
            },
            'review': {
                'reviewed': False,
                'reviewed_by': None,
                'reviewed_at': None,
                'correct': None,
                'corrected_status': None,
                'notes': None
            }
        }

        # Save metadata to JSON
        metadata_path = event_dir / 'metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(event, f, indent=2)

        # Save to database
        self.db.insert_event(event)

        return event

    def generate_event_id(self, camera_id, forklift_id, timestamp):
        """
        Generate unique event ID.

        Format: evt_YYYYMMDD_HHMMSS_<camera>_<forklift>
        """
        ts = timestamp.strftime('%Y%m%d_%H%M%S')
        forklift_clean = forklift_id.replace('-', '').lower()
        return f"evt_{ts}_{camera_id}_{forklift_clean}"

    def extract_crop(self, frame, bbox):
        """Extract forklift crop with padding."""
        x, y, w, h = bbox
        pad = 20
        x1 = max(0, x - pad)
        y1 = max(0, y - pad)
        x2 = min(frame.shape[1], x + w + pad)
        y2 = min(frame.shape[0], y + h + pad)
        return frame[y1:y2, x1:x2]

    def cleanup_tracks(self, current_time):
        """
        Remove inactive tracks.

        Tracks are considered inactive if not seen for > max_track_age seconds.
        """
        max_age = timedelta(seconds=self.config.max_track_age)
        tracks_to_remove = []

        for track_id, state in self.track_states.items():
            if current_time - state.last_seen > max_age:
                tracks_to_remove.append(track_id)

        for track_id in tracks_to_remove:
            del self.track_states[track_id]

    def get_camera_name(self, camera_id):
        """Get camera name from config."""
        # Implementation depends on config structure
        return self.config.cameras.get(camera_id, {}).get('name', camera_id)
```

---

## Zone-Based Event Creation (Optional Enhancement)

For more granular control, events can be triggered only when forklifts enter/exit specific zones:

```python
class ZoneBasedEventEngine(EventEngine):
    def __init__(self, config, database, storage):
        super().__init__(config, database, storage)
        self.zones = self.load_zones(config.zones_file)

    def load_zones(self, zones_file):
        """Load detection zones from config."""
        with open(zones_file) as f:
            zones_config = yaml.safe_load(f)
        return zones_config.get('zones', [])

    def is_in_zone(self, bbox, zone):
        """
        Check if bounding box center is inside zone polygon.

        Args:
            bbox: [x, y, w, h]
            zone: {'polygon': [[x1, y1], [x2, y2], ...]}

        Returns:
            bool
        """
        # Calculate bbox center
        center_x = bbox[0] + bbox[2] / 2
        center_y = bbox[1] + bbox[3] / 2

        # Point-in-polygon test
        polygon = zone['polygon']
        return self.point_in_polygon((center_x, center_y), polygon)

    def point_in_polygon(self, point, polygon):
        """Ray casting algorithm for point-in-polygon test."""
        x, y = point
        n = len(polygon)
        inside = False

        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y

        return inside

    def should_create_event(self, state, detection):
        """
        Override to add zone checking.

        Event created only if forklift is in a configured zone.
        """
        # First check base conditions
        if not super().should_create_event(state):
            return False

        # Check if in any zone
        bbox = detection['bbox']
        in_zone = False

        for zone in self.zones:
            if self.is_in_zone(bbox, zone):
                in_zone = True
                detection['zone'] = zone  # Attach zone info
                break

        return in_zone
```

---

## Configuration Example

```yaml
# thresholds.yaml
event_creation:
  # Minimum confidence for status classification
  min_status_confidence: 0.7

  # Minimum track duration before creating event (seconds)
  min_track_duration: 3.0

  # Cooldown period after event creation (seconds)
  cooldown_seconds: 30

  # Require state transition (LOADED ↔ UNLOADED)
  require_state_transition: true

  # Maximum track age before cleanup (seconds)
  max_track_age: 60

  # Save video clips
  save_clips: false

  # Model version
  model_version: "v1.2"
```

---

## Testing Event Logic

```python
import unittest
from datetime import datetime, timedelta

class TestEventDeduplication(unittest.TestCase):
    def setUp(self):
        self.config = EventConfig(
            min_status_confidence=0.7,
            min_track_duration=3.0,
            cooldown_seconds=30,
            require_state_transition=True
        )
        self.engine = EventEngine(self.config, mock_db, mock_storage)

    def test_no_event_without_state_transition(self):
        """No event created if status doesn't change."""
        state = TrackState(track_id=1)
        state.forklift_id = "FL-001"
        state.current_status = "LOADED"
        state.previous_status = "LOADED"  # No change
        state.status_confidence = 0.9
        state.first_seen = datetime.now() - timedelta(seconds=5)
        state.last_seen = datetime.now()

        self.assertFalse(self.engine.should_create_event(state))

    def test_event_created_on_transition(self):
        """Event created when status transitions."""
        state = TrackState(track_id=1)
        state.forklift_id = "FL-001"
        state.current_status = "LOADED"
        state.previous_status = "UNLOADED"  # Transition!
        state.status_confidence = 0.9
        state.first_seen = datetime.now() - timedelta(seconds=5)
        state.last_seen = datetime.now()

        self.assertTrue(self.engine.should_create_event(state))

    def test_cooldown_prevents_duplicate(self):
        """No event created within cooldown period."""
        state = TrackState(track_id=1)
        state.forklift_id = "FL-001"
        state.current_status = "UNLOADED"
        state.previous_status = "LOADED"
        state.status_confidence = 0.9
        state.first_seen = datetime.now() - timedelta(seconds=40)
        state.last_seen = datetime.now()
        state.last_event_created = datetime.now() - timedelta(seconds=10)  # Too recent

        self.assertFalse(self.engine.should_create_event(state))

    def test_min_track_duration(self):
        """No event for brief detections."""
        state = TrackState(track_id=1)
        state.forklift_id = "FL-001"
        state.current_status = "LOADED"
        state.previous_status = None
        state.status_confidence = 0.9
        state.first_seen = datetime.now() - timedelta(seconds=1)  # Too short
        state.last_seen = datetime.now()

        self.assertFalse(self.engine.should_create_event(state))
```

---

## Edge Cases

### 1. Rapid Status Oscillation
**Problem**: Classification flickers between LOADED/UNLOADED
**Solution**: Status buffer with majority voting (3/5 frames must agree)

### 2. Forklift Exits and Re-enters Frame
**Problem**: Track ID changes, creating duplicate event
**Solution**:
- Option A: Track by forklift_id instead of track_id (requires reliable OCR)
- Option B: Cooldown based on forklift_id globally (not per track)

### 3. Partial Load (Edge Case)
**Problem**: Classification uncertain
**Solution**: Require minimum confidence (0.7+), otherwise skip event

### 4. Multiple Forklifts Swap Positions
**Problem**: Track IDs may swap
**Solution**: Use ReID-based tracker (DeepSORT) or accept occasional errors

---

## Monitoring & Metrics

Track these metrics to tune deduplication logic:

```python
class EventMetrics:
    total_detections: int  # Total forklift detections
    total_events: int  # Events created
    event_rate: float  # Events per detection (should be low, e.g., 0.01)
    avg_track_duration: float  # Average track duration
    state_transitions: int  # Number of state changes detected
    cooldown_blocks: int  # Events blocked by cooldown
```

**Ideal Ratios:**
- Event Rate: 0.5% - 2% (1 event per 50-200 detections)
- State Transition Rate: 10% - 30% (forklifts change state regularly)
- Cooldown Blocks: 5% - 15% (some duplication prevention)

---

## Summary

**Event Creation = State Transition + Confidence + Duration + Cooldown**

This approach ensures:
- ✅ One event per meaningful state change
- ✅ No duplicate events for continuous presence
- ✅ Robust to classification noise
- ✅ Configurable for different environments
- ✅ Scales to multiple forklifts and cameras
