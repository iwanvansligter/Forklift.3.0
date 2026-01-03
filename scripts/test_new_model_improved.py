#!/usr/bin/env python3
"""
Test the newly trained model with improved tracking
One forklift = one pass through the frame (enter to exit)
"""

from pathlib import Path
import cv2
from ultralytics import YOLO
import json
from datetime import datetime

def test_model_on_video(video_path, model_path):
    """Test the trained model on a video file with improved tracking"""

    print("=" * 70)
    print("TESTING NEW FORKLIFT DETECTION MODEL (IMPROVED TRACKING)")
    print("=" * 70)

    # Load model
    print(f"\nLoading model from: {model_path}")
    model = YOLO(str(model_path))
    print("Model loaded successfully!")

    # Open video
    print(f"\nProcessing video: {video_path}")
    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        print("ERROR: Could not open video file")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    print(f"  Video FPS: {fps}")
    print(f"  Total frames: {total_frames}")
    print(f"  Duration: {duration:.1f} seconds")
    print(f"  Resolution: {frame_width}x{frame_height}")

    # Track forklifts with improved logic
    forklift_tracks = {}
    completed_tracks = []  # Tracks that have left the frame
    frame_count = 0

    # Improved parameters
    CONFIDENCE_THRESHOLD = 0.20  # Balanced confidence
    MAX_TRACKING_DISTANCE = 200  # pixels - tighter tracking
    MAX_LOST_FRAMES = 30  # frames (~1 second at 30fps) - shorter window to detect new forklifts
    MIN_DETECTION_COUNT = 8  # Minimum frames to count as real forklift

    print(f"\nDetection parameters:")
    print(f"  Confidence threshold: {CONFIDENCE_THRESHOLD}")
    print(f"  Max tracking distance: {MAX_TRACKING_DISTANCE}px")
    print(f"  Max lost frames: {MAX_LOST_FRAMES} (~{MAX_LOST_FRAMES/fps:.1f}s)")
    print(f"  Min detection count: {MIN_DETECTION_COUNT} frames")

    print(f"\nRunning detection...")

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

                    # Get bounding box
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2
                    width = x2 - x1
                    height = y2 - y1

                    # Class 0 = unloaded, 1 = loaded
                    status = "UNLOADED" if cls == 0 else "LOADED"

                    current_detections.append({
                        'center': (center_x, center_y),
                        'status': status,
                        'confidence': conf,
                        'bbox': (x1, y1, x2, y2),
                        'size': (width, height)
                    })

            # Update existing tracks
            matched_tracks = set()
            matched_detections = set()

            # Match detections to existing tracks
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
                    # Update existing track
                    detection = current_detections[best_match]
                    track["confidences"].append(detection['confidence'])
                    track["last_frame"] = frame_count
                    track["last_pos"] = detection['center']
                    track["positions"].append(detection['center'])

                    # Update status if higher confidence
                    if detection['confidence'] > max(track["confidences"][:-1], default=0):
                        track["status"] = detection['status']

                    matched_tracks.add(track_id)
                    matched_detections.add(best_match)

            # Check for tracks that have left the frame
            for track_id in list(forklift_tracks.keys()):
                if track_id not in matched_tracks:
                    frames_since_seen = frame_count - forklift_tracks[track_id]["last_frame"]

                    if frames_since_seen > MAX_LOST_FRAMES:
                        # Track has left the frame or been lost too long
                        track = forklift_tracks.pop(track_id)

                        # Only count if it was tracked long enough
                        if len(track["confidences"]) >= MIN_DETECTION_COUNT:
                            completed_tracks.append(track)

            # Create new tracks for unmatched detections
            for idx, detection in enumerate(current_detections):
                if idx not in matched_detections:
                    track_id = len(forklift_tracks) + len(completed_tracks) + 1
                    forklift_tracks[track_id] = {
                        "status": detection['status'],
                        "confidences": [detection['confidence']],
                        "first_frame": frame_count,
                        "last_frame": frame_count,
                        "last_pos": detection['center'],
                        "positions": [detection['center']],
                        "first_time": frame_count / fps if fps > 0 else 0
                    }

        frame_count += 1

        if frame_count % 150 == 0:
            print(f"  Processed {frame_count}/{total_frames} frames ({frame_count/total_frames*100:.1f}%) - Active tracks: {len(forklift_tracks)}, Completed: {len(completed_tracks)}")

    # Add remaining active tracks to completed (if they meet minimum)
    for track in forklift_tracks.values():
        if len(track["confidences"]) >= MIN_DETECTION_COUNT:
            completed_tracks.append(track)

    cap.release()

    # Print results
    print(f"\n{'='*70}")
    print("DETECTION RESULTS")
    print(f"{'='*70}")
    print(f"\nTotal forklift passes: {len(completed_tracks)}")
    print(f"\nDetailed breakdown:\n")

    for idx, track in enumerate(completed_tracks, 1):
        avg_conf = sum(track["confidences"]) / len(track["confidences"])
        first_time = track["first_time"]
        duration_frames = track["last_frame"] - track["first_frame"]
        duration_sec = duration_frames / fps if fps > 0 else 0

        print(f"Forklift Pass #{idx}:")
        print(f"  Status: {track['status']}")
        print(f"  Average confidence: {avg_conf:.3f}")
        print(f"  Detection count: {len(track['confidences'])} frames")
        print(f"  First seen at: {first_time:.1f}s")
        print(f"  Visible for: {duration_sec:.1f}s")
        print()

    # Count by status
    loaded_count = sum(1 for t in completed_tracks if t["status"] == "LOADED")
    unloaded_count = sum(1 for t in completed_tracks if t["status"] == "UNLOADED")

    print(f"Summary:")
    print(f"  Loaded: {loaded_count}")
    print(f"  Unloaded: {unloaded_count}")
    print(f"  Total passes: {len(completed_tracks)}")

    print(f"\n{'='*70}")

    return completed_tracks


if __name__ == '__main__':
    # Paths
    base_dir = Path(__file__).parent.parent
    model_path = base_dir / "runs" / "train" / "forklift_detector_n" / "weights" / "best.pt"

    # Find the most recent video in uploads
    videos_dir = base_dir / "data" / "uploads"

    if videos_dir.exists():
        video_files = list(videos_dir.glob("*.mp4"))
        if video_files:
            # Get most recent video
            video_path = max(video_files, key=lambda p: p.stat().st_mtime)
            print(f"\nUsing video: {video_path.name}")

            test_model_on_video(video_path, model_path)
        else:
            print("ERROR: No video files found in data/uploads/")
    else:
        print("ERROR: Uploads directory not found")
