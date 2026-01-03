# Detection & Classification Logic

## Overview

This document details the implementation of the core detection and classification pipeline.

---

## 1. Forklift Detection

### Model Selection: YOLOv8-Medium

**Rationale:**
- **YOLOv8-Medium**: Balance between speed (45 FPS on GPU) and accuracy (mAP ~0.94)
- **Alternatives considered**:
  - YOLOv8-Nano: Too low accuracy for production
  - YOLOv8-Large: Overkill, slower inference
  - Faster R-CNN: More accurate but 10x slower

### Training Dataset Requirements

**Minimum Dataset:**
- 5,000+ images with bounding box annotations
- Varied conditions:
  - Different forklift types (3-10 models)
  - Various angles (front, side, 3/4 view)
  - Lighting conditions (day, night, indoor, outdoor)
  - Occlusions (partial visibility)
  - Multiple forklifts in frame

**Data Sources:**
- Internal footage (2,000+ images)
- Synthetic data generation (2,000+ images)
- Public datasets (Google Open Images, COCO)
- Manual annotation using LabelImg/CVAT

### Annotation Format (YOLO)

```txt
# Format: <class_id> <x_center> <y_center> <width> <height> (normalized 0-1)
0 0.512 0.634 0.234 0.412
```

### Training Configuration

```python
from ultralytics import YOLO

# Load pretrained model
model = YOLO('yolov8m.pt')

# Train on custom dataset
results = model.train(
    data='forklift_dataset.yaml',
    epochs=100,
    imgsz=640,
    batch=16,
    device='0',  # GPU
    patience=20,
    save=True,
    project='forklift_detector',
    name='v1',
    # Data augmentation
    hsv_h=0.015,
    hsv_s=0.7,
    hsv_v=0.4,
    degrees=10.0,
    translate=0.1,
    scale=0.5,
    flipud=0.0,
    fliplr=0.5,
    mosaic=1.0
)
```

### Inference Pipeline

```python
import cv2
from ultralytics import YOLO

class ForkliftDetector:
    def __init__(self, model_path, confidence=0.6):
        self.model = YOLO(model_path)
        self.confidence = confidence

    def detect(self, frame):
        """
        Detect forklifts in a frame.

        Args:
            frame: numpy array (H, W, 3)

        Returns:
            List of detections: [{'bbox': [x, y, w, h], 'confidence': float}]
        """
        results = self.model(frame, conf=self.confidence, verbose=False)

        detections = []
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = float(box.conf[0])

                detections.append({
                    'bbox': [int(x1), int(y1), int(x2 - x1), int(y2 - y1)],
                    'confidence': confidence,
                    'class': 'forklift'
                })

        return detections
```

---

## 2. Object Tracking

### Tracker Selection: ByteTrack

**Rationale:**
- **ByteTrack**: State-of-the-art, robust to occlusions, no ReID model needed
- **Alternatives**:
  - DeepSORT: Requires ReID model (slower)
  - SORT: Less robust to occlusions

### Implementation

```python
from boxmot import BYTETracker

class ForkliftTracker:
    def __init__(self, max_age=30, min_hits=3, iou_threshold=0.3):
        """
        Initialize tracker.

        Args:
            max_age: Maximum frames to keep track alive without detections
            min_hits: Minimum consecutive detections to confirm track
            iou_threshold: IOU threshold for matching
        """
        self.tracker = BYTETracker(
            track_thresh=0.5,
            match_thresh=iou_threshold,
            track_buffer=max_age,
            frame_rate=30
        )

    def update(self, detections):
        """
        Update tracker with new detections.

        Args:
            detections: List of {'bbox': [x, y, w, h], 'confidence': float}

        Returns:
            List of tracks: [{'track_id': int, 'bbox': [x, y, w, h], 'confidence': float}]
        """
        if len(detections) == 0:
            tracks = self.tracker.update(None, None)
            return []

        # Convert to tracker format
        dets = []
        for det in detections:
            x, y, w, h = det['bbox']
            dets.append([x, y, x + w, y + h, det['confidence']])

        # Update tracker
        tracks = self.tracker.update(np.array(dets), None)

        # Convert to output format
        tracked_objects = []
        for track in tracks:
            track_id = int(track[4])
            x1, y1, x2, y2 = track[:4]

            tracked_objects.append({
                'track_id': track_id,
                'bbox': [int(x1), int(y1), int(x2 - x1), int(y2 - y1)],
                'confidence': float(track[5]) if len(track) > 5 else 1.0
            })

        return tracked_objects
```

### Track State Management

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class TrackState:
    track_id: int
    forklift_id: Optional[str] = None
    current_status: Optional[str] = None  # LOADED | UNLOADED
    status_confidence: float = 0.0
    first_seen: datetime = None
    last_seen: datetime = None
    frame_count: int = 0
    last_event_created: Optional[datetime] = None

    # Buffers for stabilization
    forklift_id_buffer: list = None  # Last N OCR results
    status_buffer: list = None  # Last N classification results

    def __post_init__(self):
        self.forklift_id_buffer = []
        self.status_buffer = []

    def update_forklift_id(self, forklift_id: str, confidence: float):
        """Add OCR result to buffer and determine stable ID."""
        self.forklift_id_buffer.append((forklift_id, confidence))

        # Keep last 10 results
        if len(self.forklift_id_buffer) > 10:
            self.forklift_id_buffer.pop(0)

        # Determine most frequent ID
        if len(self.forklift_id_buffer) >= 5:
            ids = [id for id, _ in self.forklift_id_buffer]
            most_common = max(set(ids), key=ids.count)
            count = ids.count(most_common)

            if count >= 3:  # At least 3 occurrences
                self.forklift_id = most_common

    def update_status(self, status: str, confidence: float):
        """Add classification result to buffer and determine stable status."""
        self.status_buffer.append((status, confidence))

        # Keep last 5 results
        if len(self.status_buffer) > 5:
            self.status_buffer.pop(0)

        # Determine most frequent status
        if len(self.status_buffer) >= 3:
            statuses = [s for s, _ in self.status_buffer]
            most_common = max(set(statuses), key=statuses.count)
            count = statuses.count(most_common)

            if count >= 2:  # At least 2 occurrences
                avg_conf = np.mean([c for s, c in self.status_buffer if s == most_common])
                return most_common, avg_conf

        return None, 0.0
```

---

## 3. Forklift ID Recognition (OCR)

### OCR Pipeline

**Primary: EasyOCR**
- Multi-language support
- GPU acceleration
- Good accuracy for printed text

**Fallback: PaddleOCR**
- Better for low-quality images
- Faster CPU inference

### Implementation

```python
import easyocr
import re

class ForkliftIDRecognizer:
    def __init__(self, pattern=r'^[A-Z]{2,4}-\d{2,4}$'):
        self.reader = easyocr.Reader(['en'], gpu=True)
        self.pattern = re.compile(pattern)

    def preprocess(self, crop):
        """
        Preprocess forklift crop for better OCR.

        Args:
            crop: numpy array (H, W, 3)

        Returns:
            Preprocessed image
        """
        # Convert to grayscale
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)

        # Enhance contrast (CLAHE)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Denoise
        denoised = cv2.fastNlMeansDenoising(enhanced)

        # Threshold (adaptive)
        thresh = cv2.adaptiveThreshold(
            denoised, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 11, 2
        )

        return thresh

    def recognize(self, frame, bbox):
        """
        Recognize forklift ID from frame.

        Args:
            frame: Full frame
            bbox: [x, y, w, h]

        Returns:
            {'id': str, 'confidence': float, 'regions': list}
        """
        x, y, w, h = bbox

        # Extract forklift region with padding
        pad = 20
        x1 = max(0, x - pad)
        y1 = max(0, y - pad)
        x2 = min(frame.shape[1], x + w + pad)
        y2 = min(frame.shape[0], y + h + pad)

        crop = frame[y1:y2, x1:x2]

        # Preprocess
        preprocessed = self.preprocess(crop)

        # Run OCR
        results = self.reader.readtext(preprocessed)

        # Filter and validate results
        valid_ids = []
        for (bbox_ocr, text, confidence) in results:
            # Clean text
            text = text.upper().replace(' ', '').replace('O', '0')

            # Validate against pattern
            if self.pattern.match(text):
                valid_ids.append({
                    'text': text,
                    'confidence': confidence,
                    'bbox': bbox_ocr
                })

        # Return best match
        if valid_ids:
            best = max(valid_ids, key=lambda x: x['confidence'])
            return {
                'id': best['text'],
                'confidence': best['confidence'],
                'regions': valid_ids
            }
        else:
            return {
                'id': 'UNKNOWN',
                'confidence': 0.0,
                'regions': []
            }
```

### Region-of-Interest (ROI) Strategy

Instead of OCR on entire forklift, focus on likely ID locations:

```python
def get_id_regions(bbox):
    """
    Extract likely ID regions from forklift bbox.

    Args:
        bbox: [x, y, w, h]

    Returns:
        List of regions: [{'name': str, 'bbox': [x, y, w, h]}]
    """
    x, y, w, h = bbox

    regions = [
        {
            'name': 'front_top',
            'bbox': [x + int(w * 0.3), y, int(w * 0.4), int(h * 0.2)]
        },
        {
            'name': 'front_middle',
            'bbox': [x + int(w * 0.2), y + int(h * 0.3), int(w * 0.6), int(h * 0.3)]
        },
        {
            'name': 'side_left',
            'bbox': [x, y + int(h * 0.2), int(w * 0.3), int(h * 0.4)]
        },
        {
            'name': 'side_right',
            'bbox': [x + int(w * 0.7), y + int(h * 0.2), int(w * 0.3), int(h * 0.4)]
        }
    ]

    return regions
```

---

## 4. Load Classification

### Dual Strategy Approach

#### Strategy 1: Pallet/Load Detector (Primary)

**Model**: YOLOv8-Nano (fast, single class: "pallet")

```python
class PalletDetector:
    def __init__(self, model_path, confidence=0.6):
        self.model = YOLO(model_path)
        self.confidence = confidence

    def detect(self, frame, forklift_bbox):
        """
        Detect pallet in fork region.

        Args:
            frame: Full frame
            forklift_bbox: [x, y, w, h]

        Returns:
            {'pallet_detected': bool, 'confidence': float, 'bbox': [x, y, w, h] or None}
        """
        x, y, w, h = forklift_bbox

        # Extract fork region (lower 30% of forklift)
        fork_y = y + int(h * 0.7)
        fork_h = int(h * 0.3)
        fork_region = frame[fork_y:fork_y + fork_h, x:x + w]

        # Run detection
        results = self.model(fork_region, conf=self.confidence, verbose=False)

        if len(results[0].boxes) > 0:
            # Pallet detected
            box = results[0].boxes[0]
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            confidence = float(box.conf[0])

            return {
                'pallet_detected': True,
                'confidence': confidence,
                'bbox': [int(x1), int(y1), int(x2 - x1), int(y2 - y1)]
            }
        else:
            return {
                'pallet_detected': False,
                'confidence': 0.0,
                'bbox': None
            }
```

#### Strategy 2: Binary Classifier (Fallback)

**Model**: ResNet18 fine-tuned for binary classification

```python
import torch
import torchvision.transforms as transforms
from torchvision.models import resnet18

class LoadClassifier:
    def __init__(self, model_path):
        self.model = resnet18(pretrained=False)
        self.model.fc = torch.nn.Linear(512, 2)  # Binary: loaded/unloaded
        self.model.load_state_dict(torch.load(model_path))
        self.model.eval()

        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406],
                               std=[0.229, 0.224, 0.225])
        ])

    def classify(self, frame, forklift_bbox):
        """
        Classify forklift as loaded or unloaded.

        Args:
            frame: Full frame
            forklift_bbox: [x, y, w, h]

        Returns:
            {'status': 'LOADED' or 'UNLOADED', 'confidence': float}
        """
        x, y, w, h = forklift_bbox

        # Extract fork region
        fork_y = y + int(h * 0.7)
        fork_h = int(h * 0.3)
        fork_region = frame[fork_y:fork_y + fork_h, x:x + w]

        # Preprocess
        input_tensor = self.transform(fork_region).unsqueeze(0)

        # Inference
        with torch.no_grad():
            output = self.model(input_tensor)
            probabilities = torch.nn.functional.softmax(output[0], dim=0)

        loaded_prob = probabilities[1].item()
        unloaded_prob = probabilities[0].item()

        if loaded_prob > unloaded_prob:
            return {'status': 'LOADED', 'confidence': loaded_prob}
        else:
            return {'status': 'UNLOADED', 'confidence': unloaded_prob}
```

#### Hybrid Approach

```python
class HybridLoadClassifier:
    def __init__(self, pallet_detector, binary_classifier, pallet_threshold=0.6):
        self.pallet_detector = pallet_detector
        self.binary_classifier = binary_classifier
        self.pallet_threshold = pallet_threshold

    def classify(self, frame, forklift_bbox):
        """
        Classify using hybrid approach.

        Args:
            frame: Full frame
            forklift_bbox: [x, y, w, h]

        Returns:
            {'status': str, 'confidence': float, 'method': str}
        """
        # Try pallet detector first
        pallet_result = self.pallet_detector.detect(frame, forklift_bbox)

        if pallet_result['pallet_detected'] and pallet_result['confidence'] >= self.pallet_threshold:
            return {
                'status': 'LOADED',
                'confidence': pallet_result['confidence'],
                'method': 'pallet_detector'
            }

        # Fallback to binary classifier
        classifier_result = self.binary_classifier.classify(frame, forklift_bbox)

        # If pallet detector found something weak, combine with classifier
        if pallet_result['pallet_detected'] and classifier_result['status'] == 'LOADED':
            # Both agree on LOADED
            combined_conf = (pallet_result['confidence'] + classifier_result['confidence']) / 2
            return {
                'status': 'LOADED',
                'confidence': combined_conf,
                'method': 'hybrid'
            }

        return {
            'status': classifier_result['status'],
            'confidence': classifier_result['confidence'],
            'method': 'binary_classifier'
        }
```

---

## 5. Rule-Based MVP Approach

For quick MVP without ML training:

```python
class RuleBasedLoadClassifier:
    def classify(self, frame, forklift_bbox):
        """
        Simple rule-based classification.

        Logic:
        - Extract fork region
        - Analyze pixel variance and mean intensity
        - High variance + medium intensity = LOADED
        - Low variance = UNLOADED
        """
        x, y, w, h = forklift_bbox

        # Extract fork region (lower 30%)
        fork_y = y + int(h * 0.7)
        fork_h = int(h * 0.3)
        fork_region = frame[fork_y:fork_y + fork_h, x:x + w]

        # Convert to grayscale
        gray = cv2.cvtColor(fork_region, cv2.COLOR_BGR2GRAY)

        # Calculate features
        mean_intensity = np.mean(gray)
        variance = np.var(gray)
        edge_density = self._calculate_edge_density(gray)

        # Simple thresholds (tune based on your environment)
        if variance > 1000 and edge_density > 0.1:
            return {'status': 'LOADED', 'confidence': 0.7, 'method': 'rule_based'}
        else:
            return {'status': 'UNLOADED', 'confidence': 0.7, 'method': 'rule_based'}

    def _calculate_edge_density(self, gray):
        """Calculate ratio of edge pixels."""
        edges = cv2.Canny(gray, 50, 150)
        return np.sum(edges > 0) / (edges.shape[0] * edges.shape[1])
```

---

## 6. Complete Inference Pipeline

```python
class ForkliftInferencePipeline:
    def __init__(self, detector, tracker, ocr, classifier):
        self.detector = detector
        self.tracker = tracker
        self.ocr = ocr
        self.classifier = classifier
        self.track_states = {}  # track_id -> TrackState

    def process_frame(self, frame, frame_number, timestamp):
        """
        Process a single frame.

        Args:
            frame: numpy array
            frame_number: int
            timestamp: datetime

        Returns:
            List of tracked forklifts with all attributes
        """
        # 1. Detect forklifts
        detections = self.detector.detect(frame)

        # 2. Track objects
        tracks = self.tracker.update(detections)

        # 3. Process each track
        results = []
        for track in tracks:
            track_id = track['track_id']
            bbox = track['bbox']

            # Get or create track state
            if track_id not in self.track_states:
                self.track_states[track_id] = TrackState(
                    track_id=track_id,
                    first_seen=timestamp
                )

            state = self.track_states[track_id]
            state.last_seen = timestamp
            state.frame_count += 1

            # 4. OCR (every 5 frames to reduce computation)
            if state.frame_count % 5 == 0:
                ocr_result = self.ocr.recognize(frame, bbox)
                state.update_forklift_id(ocr_result['id'], ocr_result['confidence'])

            # 5. Load classification (every frame)
            class_result = self.classifier.classify(frame, bbox)
            stable_status, status_conf = state.update_status(
                class_result['status'],
                class_result['confidence']
            )

            # Update current status if stable
            if stable_status:
                state.current_status = stable_status
                state.status_confidence = status_conf

            # 6. Build result
            results.append({
                'track_id': track_id,
                'bbox': bbox,
                'forklift_id': state.forklift_id or 'UNKNOWN',
                'status': state.current_status,
                'status_confidence': state.status_confidence,
                'detection_confidence': track['confidence'],
                'frame_count': state.frame_count,
                'track_duration': (timestamp - state.first_seen).total_seconds()
            })

        return results
```

---

## Summary

### MVP Path (Fast, No Training)
1. **Detection**: Use pretrained YOLO or Detectron2 with "person" class (forklifts often detected as vehicles)
2. **Tracking**: ByteTrack
3. **OCR**: EasyOCR with pattern matching
4. **Classification**: Rule-based (pixel analysis)

### Production Path (Best Accuracy)
1. **Detection**: Custom trained YOLOv8-medium (5k+ images)
2. **Tracking**: ByteTrack
3. **OCR**: EasyOCR + ROI strategy
4. **Classification**: Hybrid (pallet detector + binary classifier)

### Timeline
- MVP: 1-2 weeks
- Production: 4-6 weeks (including data collection and training)
