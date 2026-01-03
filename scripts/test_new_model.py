#!/usr/bin/env python3
"""
Test the newly trained model on a video
"""

from pathlib import Path
import cv2
from ultralytics import YOLO
import json
from datetime import datetime

def test_model_on_video(video_path, model_path):
    """Test the trained model on a video file"""

    print("=" * 70)
    print("TESTING NEW FORKLIFT DETECTION MODEL")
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

    print(f"  Video FPS: {fps}")
    print(f"  Total frames: {total_frames}")
    print(f"  Duration: {duration:.1f} seconds")

    # Track forklifts
    forklift_tracks = {}
    frame_count = 0

    print(f"\nRunning detection (every 3rd frame)...")
    print(f"Confidence threshold: 0.15")

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        # Process every 3rd frame
        if frame_count % 3 == 0:
            results = model(frame, conf=0.15, verbose=False)

            for result in results:
                boxes = result.boxes
                for box in boxes:
                    cls = int(box.cls[0])
                    conf = float(box.conf[0])

                    # Get bounding box
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    center_x = (x1 + x2) / 2
                    center_y = (y1 + y2) / 2

                    # Class 0 = unloaded, 1 = loaded
                    status = "UNLOADED" if cls == 0 else "LOADED"

                    # Try to match with existing track
                    track_id = None
                    min_distance = 300

                    for tid, track in forklift_tracks.items():
                        if track["last_frame"] >= frame_count - 50:
                            last_x, last_y = track["last_pos"]
                            distance = ((center_x - last_x)**2 + (center_y - last_y)**2)**0.5

                            if distance < min_distance:
                                min_distance = distance
                                track_id = tid

                    # Create new track or update existing
                    if track_id is None:
                        track_id = len(forklift_tracks) + 1
                        forklift_tracks[track_id] = {
                            "status": status,
                            "confidences": [conf],
                            "first_frame": frame_count,
                            "last_frame": frame_count,
                            "last_pos": (center_x, center_y),
                            "first_time": frame_count / fps if fps > 0 else 0
                        }
                    else:
                        forklift_tracks[track_id]["confidences"].append(conf)
                        forklift_tracks[track_id]["last_frame"] = frame_count
                        forklift_tracks[track_id]["last_pos"] = (center_x, center_y)
                        if conf > max(forklift_tracks[track_id]["confidences"][:-1], default=0):
                            forklift_tracks[track_id]["status"] = status

        frame_count += 1

        if frame_count % 100 == 0:
            print(f"  Processed {frame_count}/{total_frames} frames ({frame_count/total_frames*100:.1f}%)")

    cap.release()

    # Print results
    print(f"\n{'='*70}")
    print("DETECTION RESULTS")
    print(f"{'='*70}")
    print(f"\nTotal forklifts detected: {len(forklift_tracks)}")
    print(f"\nDetailed breakdown:\n")

    for track_id, track in sorted(forklift_tracks.items()):
        avg_conf = sum(track["confidences"]) / len(track["confidences"])
        first_time = track["first_time"]
        duration_frames = track["last_frame"] - track["first_frame"]
        duration_sec = duration_frames / fps if fps > 0 else 0

        print(f"Forklift #{track_id}:")
        print(f"  Status: {track['status']}")
        print(f"  Average confidence: {avg_conf:.3f}")
        print(f"  Detection count: {len(track['confidences'])} frames")
        print(f"  First seen at: {first_time:.1f}s")
        print(f"  Visible for: {duration_sec:.1f}s")
        print()

    # Count by status
    loaded_count = sum(1 for t in forklift_tracks.values() if t["status"] == "LOADED")
    unloaded_count = sum(1 for t in forklift_tracks.values() if t["status"] == "UNLOADED")

    print(f"Summary:")
    print(f"  Loaded: {loaded_count}")
    print(f"  Unloaded: {unloaded_count}")
    print(f"  Total: {len(forklift_tracks)}")

    print(f"\n{'='*70}")

    return forklift_tracks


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
