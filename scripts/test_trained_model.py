#!/usr/bin/env python3
"""
Test and Validate Trained Forklift Detection Model
Run inference on images, videos, or camera feed with your custom model
"""

from ultralytics import YOLO
import cv2
from pathlib import Path
import argparse
import time
from datetime import datetime
import json


def test_on_image(model_path, image_path, conf_threshold=0.5, save_output=True):
    """Test model on a single image"""
    print(f"🖼️  Testing on image: {image_path}")

    model = YOLO(model_path)
    results = model(image_path, conf=conf_threshold)

    # Get predictions
    detections = []
    for box in results[0].boxes:
        class_id = int(box.cls)
        confidence = float(box.conf)
        class_name = model.names[class_id]
        x1, y1, x2, y2 = box.xyxy[0].tolist()

        detection = {
            'class': class_name,
            'confidence': confidence,
            'bbox': [x1, y1, x2, y2]
        }
        detections.append(detection)

        print(f"   ✓ Detected: {class_name} (confidence: {confidence:.2f})")

    if not detections:
        print("   ℹ️  No forklifts detected")

    # Save annotated image
    if save_output:
        annotated = results[0].plot()
        output_path = Path(image_path).stem + '_detected.jpg'
        cv2.imwrite(output_path, annotated)
        print(f"   💾 Saved result to: {output_path}")

    # Show image
    results[0].show()

    return detections


def test_on_video(model_path, video_path, conf_threshold=0.5, save_output=True):
    """Test model on video file"""
    print(f"🎥 Testing on video: {video_path}")

    model = YOLO(model_path)
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print(f"❌ Error: Cannot open video {video_path}")
        return

    # Video properties
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    print(f"   Resolution: {width}x{height}")
    print(f"   FPS: {fps}")
    print(f"   Total frames: {total_frames}")

    # Video writer
    output_writer = None
    if save_output:
        output_path = Path(video_path).stem + '_detected.mp4'
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        output_writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        print(f"   💾 Saving to: {output_path}")

    # Statistics
    stats = {
        'total_frames': 0,
        'frames_with_forklifts': 0,
        'total_detections': 0,
        'class_counts': {}
    }

    frame_count = 0
    start_time = time.time()

    print("\n   Processing video... Press 'q' to quit")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Run inference
        results = model(frame, conf=conf_threshold, verbose=False)

        # Get detections
        detections = []
        for box in results[0].boxes:
            class_id = int(box.cls)
            class_name = model.names[class_id]
            confidence = float(box.conf)

            detections.append({
                'class': class_name,
                'confidence': confidence
            })

            # Update stats
            stats['class_counts'][class_name] = stats['class_counts'].get(class_name, 0) + 1

        # Update stats
        stats['total_frames'] += 1
        stats['total_detections'] += len(detections)
        if detections:
            stats['frames_with_forklifts'] += 1

        # Annotate frame
        annotated = results[0].plot()

        # Save frame
        if output_writer:
            output_writer.write(annotated)

        # Display
        cv2.imshow('Forklift Detection', annotated)

        # Progress
        if frame_count % 30 == 0:
            progress = (frame_count / total_frames) * 100
            print(f"   Progress: {progress:.1f}% ({frame_count}/{total_frames})", end='\r')

        frame_count += 1

        if cv2.waitKey(1) & 0xFF == ord('q'):
            print("\n   ⚠️  Stopped by user")
            break

    # Cleanup
    cap.release()
    if output_writer:
        output_writer.release()
    cv2.destroyAllWindows()

    # Print statistics
    elapsed = time.time() - start_time
    fps_processed = frame_count / elapsed

    print(f"\n\n   📊 Video Statistics:")
    print(f"      Processed: {frame_count} frames in {elapsed:.1f}s ({fps_processed:.1f} FPS)")
    print(f"      Frames with forklifts: {stats['frames_with_forklifts']} ({stats['frames_with_forklifts']/frame_count*100:.1f}%)")
    print(f"      Total detections: {stats['total_detections']}")
    print(f"\n   📈 Class Distribution:")
    for class_name, count in stats['class_counts'].items():
        print(f"      {class_name}: {count}")

    return stats


def test_on_camera(model_path, camera_id=0, conf_threshold=0.5):
    """Test model on live camera feed"""
    print(f"📹 Testing on camera {camera_id}")

    model = YOLO(model_path)
    cap = cv2.VideoCapture(camera_id)

    if not cap.isOpened():
        print(f"❌ Error: Cannot open camera {camera_id}")
        return

    # Statistics
    stats = {
        'frames': 0,
        'detections': 0,
        'class_counts': {}
    }

    print("\n   Camera feed active - Press 'q' to quit")
    print("   Press 's' to save snapshot")

    start_time = time.time()
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Error reading from camera")
            break

        # Run inference
        results = model(frame, conf=conf_threshold, verbose=False)

        # Get detections
        current_detections = []
        for box in results[0].boxes:
            class_id = int(box.cls)
            class_name = model.names[class_id]
            confidence = float(box.conf)

            current_detections.append({
                'class': class_name,
                'confidence': confidence
            })

            # Update stats
            stats['class_counts'][class_name] = stats['class_counts'].get(class_name, 0) + 1

        stats['frames'] += 1
        stats['detections'] += len(current_detections)

        # Annotate frame
        annotated = results[0].plot()

        # Add FPS counter
        if frame_count > 0:
            elapsed = time.time() - start_time
            fps = frame_count / elapsed
            cv2.putText(annotated, f'FPS: {fps:.1f}', (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Add detection count
        cv2.putText(annotated, f'Detections: {len(current_detections)}', (10, 70),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        # Display
        cv2.imshow('Forklift Detection - Live Camera', annotated)

        frame_count += 1

        # Keyboard controls
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            snapshot_path = f"snapshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(snapshot_path, annotated)
            print(f"   📸 Saved snapshot to: {snapshot_path}")

    # Cleanup
    cap.release()
    cv2.destroyAllWindows()

    # Print statistics
    elapsed = time.time() - start_time
    avg_fps = frame_count / elapsed

    print(f"\n\n   📊 Session Statistics:")
    print(f"      Frames processed: {stats['frames']}")
    print(f"      Total detections: {stats['detections']}")
    print(f"      Average FPS: {avg_fps:.1f}")
    print(f"\n   📈 Class Distribution:")
    for class_name, count in stats['class_counts'].items():
        print(f"      {class_name}: {count}")


def validate_model(model_path, data_yaml='dataset/forklift/data.yaml'):
    """Run validation on test/val dataset"""
    print(f"🔍 Validating model: {model_path}")
    print(f"   Dataset config: {data_yaml}")

    model = YOLO(model_path)
    results = model.val(data=data_yaml, verbose=True)

    print("\n" + "=" * 70)
    print("📊 VALIDATION RESULTS")
    print("=" * 70)

    # Box metrics
    print(f"\n🎯 Detection Metrics:")
    print(f"   mAP50:      {results.box.map50:.4f}  (IoU threshold 0.5)")
    print(f"   mAP50-95:   {results.box.map:.4f}  (IoU thresholds 0.5-0.95)")
    print(f"   Precision:  {results.box.mp:.4f}  (How many detections are correct)")
    print(f"   Recall:     {results.box.mr:.4f}  (How many objects are found)")

    # Per-class metrics
    if hasattr(results.box, 'maps'):
        print(f"\n📊 Per-Class mAP50:")
        for i, class_name in enumerate(model.names.values()):
            print(f"   {class_name}: {results.box.maps[i]:.4f}")

    # Interpretation
    print(f"\n💡 Interpretation:")
    if results.box.map50 >= 0.85:
        print("   ✅ Excellent detection performance!")
    elif results.box.map50 >= 0.70:
        print("   ✓ Good detection performance")
    elif results.box.map50 >= 0.50:
        print("   ⚠️  Fair performance - consider more training")
    else:
        print("   ❌ Poor performance - need more/better training data")

    if results.box.mp >= 0.80 and results.box.mr >= 0.80:
        print("   ✅ Good precision and recall balance")
    elif results.box.mp < results.box.mr:
        print("   ⚠️  Precision < Recall: Model has many false positives")
        print("      → Increase confidence threshold or add more negative examples")
    else:
        print("   ⚠️  Recall < Precision: Model misses some objects")
        print("      → Add more training examples or lower confidence threshold")

    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Test Forklift Detection Model')
    parser.add_argument('model', type=str, help='Path to trained model (.pt file)')
    parser.add_argument('--mode', '-m', type=str, default='image',
                       choices=['image', 'video', 'camera', 'validate'],
                       help='Testing mode')
    parser.add_argument('--source', '-s', type=str, default=None,
                       help='Image/video path or camera ID')
    parser.add_argument('--conf', '-c', type=float, default=0.5,
                       help='Confidence threshold (0.0-1.0)')
    parser.add_argument('--no-save', action='store_true',
                       help='Do not save output')
    parser.add_argument('--data', '-d', type=str, default='dataset/forklift/data.yaml',
                       help='Dataset YAML for validation mode')

    args = parser.parse_args()

    if args.mode == 'image':
        if not args.source:
            print("❌ Error: --source required for image mode")
        else:
            test_on_image(args.model, args.source, args.conf, not args.no_save)

    elif args.mode == 'video':
        if not args.source:
            print("❌ Error: --source required for video mode")
        else:
            test_on_video(args.model, args.source, args.conf, not args.no_save)

    elif args.mode == 'camera':
        camera_id = int(args.source) if args.source else 0
        test_on_camera(args.model, camera_id, args.conf)

    elif args.mode == 'validate':
        validate_model(args.model, args.data)
