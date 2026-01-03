#!/usr/bin/env python3
"""
Simple forklift detection test with laptop/USB camera.

This script provides a quick way to test the detection pipeline
without running the full system (no database, no API, no frontend).

Perfect for:
- Testing laptop camera
- Verifying model works
- Quick debugging
- Demo/proof of concept
"""

import cv2
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from ultralytics import YOLO
    print("✅ YOLOv8 library loaded")
except ImportError:
    print("❌ ultralytics not installed. Run: pip install ultralytics")
    sys.exit(1)


class SimpleForklifDetector:
    """Simple forklift detector for testing."""

    def __init__(self, model_path="models/forklift_detector_v1.pt", confidence=0.3):
        """
        Initialize detector.

        Args:
            model_path: Path to YOLO model weights
            confidence: Detection confidence threshold (0-1)
        """
        print(f"Loading model from: {model_path}")

        if not os.path.exists(model_path):
            print(f"❌ Model not found: {model_path}")
            print("\nDownload model first:")
            print("  wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n.pt \\")
            print(f"    -O {model_path}")
            sys.exit(1)

        self.model = YOLO(model_path)
        self.confidence = confidence
        print(f"✅ Model loaded (confidence threshold: {confidence})")

    def detect(self, frame):
        """
        Detect objects in frame.

        Args:
            frame: OpenCV image (numpy array)

        Returns:
            List of detections: [{'bbox': [x,y,w,h], 'confidence': float, 'class': str}]
        """
        results = self.model(frame, conf=self.confidence, verbose=False)

        detections = []
        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = float(box.conf[0])
                class_id = int(box.cls[0])
                class_name = self.model.names[class_id]

                detections.append({
                    'bbox': [int(x1), int(y1), int(x2 - x1), int(y2 - y1)],
                    'confidence': confidence,
                    'class': class_name
                })

        return detections

    def draw_detections(self, frame, detections):
        """
        Draw bounding boxes on frame.

        Args:
            frame: OpenCV image
            detections: List of detection dicts

        Returns:
            Annotated frame
        """
        annotated = frame.copy()

        for det in detections:
            x, y, w, h = det['bbox']
            conf = det['confidence']
            class_name = det['class']

            # Draw bounding box (green)
            cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 0), 2)

            # Draw label background
            label = f"{class_name}: {conf:.2f}"
            label_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(annotated, (x, y - 20), (x + label_size[0], y), (0, 255, 0), -1)

            # Draw label text
            cv2.putText(annotated, label, (x, y - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

        return annotated


def main():
    """Main function."""
    print("=" * 60)
    print("Forklift Detection Test - Laptop Camera")
    print("=" * 60)

    # Configuration
    CAMERA_INDEX = 0  # Change to 1, 2, etc. for USB camera
    MODEL_PATH = "models/forklift_detector_v1.pt"
    CONFIDENCE = 0.3  # Lower threshold for testing

    # Allow command line arguments
    if len(sys.argv) > 1:
        try:
            CAMERA_INDEX = int(sys.argv[1])
        except ValueError:
            print("Usage: python test_detection_laptop.py [camera_index] [confidence]")
            print("Example: python test_detection_laptop.py 0 0.5")
            sys.exit(1)

    if len(sys.argv) > 2:
        CONFIDENCE = float(sys.argv[2])

    print(f"\nConfiguration:")
    print(f"  Camera Index: {CAMERA_INDEX}")
    print(f"  Model: {MODEL_PATH}")
    print(f"  Confidence: {CONFIDENCE}")
    print()

    # Initialize detector
    detector = SimpleForklifDetector(MODEL_PATH, CONFIDENCE)

    # Open camera
    print(f"Opening camera {CAMERA_INDEX}...")
    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():
        print(f"❌ Could not open camera {CAMERA_INDEX}")
        print("\nTroubleshooting:")
        print("  1. Run: python scripts/test_cameras.py")
        print("  2. Try different camera index: python test_detection_laptop.py 1")
        print("  3. Close other apps using camera (Zoom, Teams, etc.)")
        sys.exit(1)

    # Get camera properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    print(f"✅ Camera opened successfully")
    print(f"   Resolution: {width}x{height}")
    print(f"   FPS: {fps}")
    print()
    print("Press 'q' to quit, 's' to save screenshot")
    print("=" * 60)
    print()

    frame_count = 0
    detection_count = 0

    try:
        while True:
            ret, frame = cap.read()

            if not ret:
                print("❌ Failed to read frame")
                break

            frame_count += 1

            # Run detection every frame (can be changed to every N frames for performance)
            detections = detector.detect(frame)

            if detections:
                detection_count += len(detections)
                print(f"Frame {frame_count}: Found {len(detections)} object(s)")
                for det in detections:
                    print(f"  - {det['class']}: {det['confidence']:.2f}")

            # Draw detections
            annotated = detector.draw_detections(frame, detections)

            # Add info text
            info_text = f"Frame: {frame_count} | Detections: {len(detections)}"
            cv2.putText(annotated, info_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            # Display
            cv2.imshow('Forklift Detection Test (Press q to quit)', annotated)

            # Handle key press
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                print("\nQuitting...")
                break
            elif key == ord('s'):
                filename = f"detection_screenshot_{frame_count}.jpg"
                cv2.imwrite(filename, annotated)
                print(f"Screenshot saved: {filename}")

    except KeyboardInterrupt:
        print("\n\nInterrupted by user")

    finally:
        # Cleanup
        cap.release()
        cv2.destroyAllWindows()

        # Summary
        print()
        print("=" * 60)
        print("SUMMARY")
        print("=" * 60)
        print(f"Total frames processed: {frame_count}")
        print(f"Total detections: {detection_count}")
        if frame_count > 0:
            print(f"Average detections per frame: {detection_count / frame_count:.2f}")
        print()
        print("Tips:")
        print("  - Point camera at forklift images/videos for testing")
        print("  - Lower confidence (-c 0.2) for more detections")
        print("  - Use toy forklifts or printed images for demo")
        print()


if __name__ == "__main__":
    main()
