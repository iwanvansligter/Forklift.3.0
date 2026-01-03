#!/usr/bin/env python3
"""
Run forklift detection with custom trained model
Use this script after training your own model
"""

from ultralytics import YOLO
import cv2
from pathlib import Path
import argparse
from datetime import datetime
import json


def run_detection(
    model_path='models/forklift_detector_custom.pt',
    source=0,  # 0 for webcam, or path to video/image
    conf_threshold=0.5,
    save_events=True,
    display=True
):
    """
    Run forklift detection with custom model

    Args:
        model_path: Path to your trained .pt model
        source: Camera ID (0, 1, ...) or path to video/image
        conf_threshold: Minimum confidence for detections (0.0-1.0)
        save_events: Save detection events to JSON
        display: Show video window
    """

    print("=" * 70)
    print("🚜 FORKLIFT DETECTION - CUSTOM MODEL")
    print("=" * 70)

    # Check if model exists
    model_path = Path(model_path)
    if not model_path.exists():
        print(f"❌ Model not found: {model_path}")
        print("\n💡 Available options:")
        print("   1. Train a custom model:")
        print("      python scripts/train_forklift_model.py")
        print("\n   2. Use the default model:")
        print("      Change model_path to 'models/forklift_detector_v1.pt'")
        return

    print(f"📦 Loading model: {model_path}")
    model = YOLO(str(model_path))

    print(f"\n🎯 Model classes:")
    for class_id, class_name in model.names.items():
        print(f"   {class_id}: {class_name}")

    # Determine source type
    if isinstance(source, int):
        print(f"\n📹 Opening camera {source}")
        source_type = "camera"
    elif Path(source).suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp']:
        print(f"\n🖼️  Processing image: {source}")
        source_type = "image"
    else:
        print(f"\n🎥 Processing video: {source}")
        source_type = "video"

    print(f"   Confidence threshold: {conf_threshold}")
    print(f"   Save events: {save_events}")
    print("=" * 70)

    # Open video capture
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print(f"❌ Error: Cannot open {source}")
        return

    # Statistics
    stats = {
        'total_frames': 0,
        'detections': 0,
        'forklift_loaded': 0,
        'forklift_unloaded': 0,
        'events': []
    }

    # Events storage
    events_file = Path('data/forklift_logs/forklift_events.json')
    events_file.parent.mkdir(parents=True, exist_ok=True)

    # Load existing events
    existing_events = []
    if events_file.exists() and save_events:
        with open(events_file, 'r') as f:
            existing_events = json.load(f)

    print("\n🚀 Detection started - Press 'q' to quit, 's' to save snapshot\n")

    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            if source_type == "image":
                break
            print("\n⚠️  End of video or camera disconnected")
            break

        # Run inference
        results = model(frame, conf=conf_threshold, verbose=False)

        # Process detections
        current_detections = []
        for box in results[0].boxes:
            class_id = int(box.cls)
            class_name = model.names[class_id]
            confidence = float(box.conf)
            x1, y1, x2, y2 = box.xyxy[0].tolist()

            detection = {
                'class': class_name,
                'confidence': confidence,
                'bbox': [int(x1), int(y1), int(x2), int(y2)]
            }
            current_detections.append(detection)

            # Update stats
            stats['detections'] += 1
            if 'loaded' in class_name.lower():
                stats['forklift_loaded'] += 1
            else:
                stats['forklift_unloaded'] += 1

            # Create event
            if save_events:
                event = {
                    'event_id': f'evt_{frame_count}_{int(confidence*100)}',
                    'timestamp': datetime.now().isoformat(),
                    'forklift_id': f'FL-{frame_count:04d}',
                    'status': 'LOADED' if 'loaded' in class_name.lower() else 'UNLOADED',
                    'confidence': round(confidence, 2),
                    'source': source_type,
                    'bbox': detection['bbox']
                }
                stats['events'].append(event)

            # Print detection
            status_emoji = "📦" if 'loaded' in class_name.lower() else "🔓"
            print(f"{status_emoji} Frame {frame_count}: {class_name} ({confidence:.2f})")

        stats['total_frames'] += 1

        # Annotate frame
        annotated = results[0].plot()

        # Add info overlay
        info_text = f"Frame: {frame_count} | Detections: {len(current_detections)}"
        cv2.putText(annotated, info_text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # Add stats overlay
        stats_text = f"Loaded: {stats['forklift_loaded']} | Unloaded: {stats['forklift_unloaded']}"
        cv2.putText(annotated, stats_text, (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # Display
        if display:
            cv2.imshow('Forklift Detection', annotated)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("\n⚠️  Stopped by user")
                break
            elif key == ord('s'):
                snapshot_path = f"snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                cv2.imwrite(snapshot_path, annotated)
                print(f"   📸 Saved snapshot: {snapshot_path}")

        frame_count += 1

        # For images, wait longer
        if source_type == "image" and display:
            cv2.waitKey(0)
            break

    # Cleanup
    cap.release()
    if display:
        cv2.destroyAllWindows()

    # Save events
    if save_events and stats['events']:
        # Add new events to beginning of list
        all_events = stats['events'] + existing_events
        # Keep only last 1000 events
        all_events = all_events[:1000]

        with open(events_file, 'w') as f:
            json.dump(all_events, f, indent=2)

        print(f"\n💾 Saved {len(stats['events'])} events to {events_file}")

    # Print summary
    print("\n" + "=" * 70)
    print("📊 DETECTION SUMMARY")
    print("=" * 70)
    print(f"   Frames processed: {stats['total_frames']}")
    print(f"   Total detections: {stats['detections']}")
    print(f"   Loaded forklifts: {stats['forklift_loaded']}")
    print(f"   Unloaded forklifts: {stats['forklift_unloaded']}")
    if stats['total_frames'] > 0:
        detection_rate = (len([e for e in stats['events']]) / stats['total_frames']) * 100
        print(f"   Detection rate: {detection_rate:.1f}%")
    print("=" * 70)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run Forklift Detection with Custom Model')
    parser.add_argument('--model', '-m', type=str,
                       default='models/forklift_detector_custom.pt',
                       help='Path to trained model (.pt file)')
    parser.add_argument('--source', '-s', type=str, default='0',
                       help='Camera ID (0, 1, ...) or path to video/image')
    parser.add_argument('--conf', '-c', type=float, default=0.5,
                       help='Confidence threshold (0.0-1.0)')
    parser.add_argument('--no-save', action='store_true',
                       help='Do not save detection events')
    parser.add_argument('--no-display', action='store_true',
                       help='Do not display video window')

    args = parser.parse_args()

    # Convert source to int if it's a number
    source = args.source
    if source.isdigit():
        source = int(source)

    run_detection(
        model_path=args.model,
        source=source,
        conf_threshold=args.conf,
        save_events=not args.no_save,
        display=not args.no_display
    )
