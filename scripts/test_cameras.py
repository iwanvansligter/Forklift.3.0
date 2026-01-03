#!/usr/bin/env python3
"""
Test all available cameras and display their properties.

This script helps identify which camera device indices are available
on your system for use with the forklift detection system.
"""

import cv2
import sys


def test_cameras(max_cameras=5):
    """
    Test camera devices 0 through max_cameras-1.

    Args:
        max_cameras: Maximum number of camera indices to test
    """
    print("=" * 60)
    print("Camera Detection Test")
    print("=" * 60)
    print(f"Testing camera indices 0-{max_cameras-1}...\n")

    available_cameras = []

    for i in range(max_cameras):
        print(f"Testing camera {i}...", end=" ")
        cap = cv2.VideoCapture(i)

        if cap.isOpened():
            ret, frame = cap.read()

            if ret and frame is not None:
                height, width = frame.shape[:2]
                fps = cap.get(cv2.CAP_PROP_FPS)

                print("✅ FOUND")
                print(f"   Resolution: {width}x{height}")
                print(f"   FPS: {fps if fps > 0 else 'Unknown'}")
                print(f"   Backend: {cap.getBackendName()}")

                available_cameras.append({
                    'index': i,
                    'width': width,
                    'height': height,
                    'fps': fps
                })

                # Try to display frame (optional, may not work in headless environments)
                try:
                    cv2.imshow(f'Camera {i} - Press any key to continue', frame)
                    print(f"   Preview window opened. Press any key to continue...")
                    cv2.waitKey(2000)  # Show for 2 seconds or until key press
                    cv2.destroyAllWindows()
                except:
                    print(f"   (Preview not available in this environment)")

            else:
                print("❌ FAILED (could not read frame)")

            cap.release()
        else:
            print("❌ NOT AVAILABLE")

        print()

    # Summary
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)

    if available_cameras:
        print(f"✅ Found {len(available_cameras)} camera(s):\n")

        for cam in available_cameras:
            print(f"   Camera {cam['index']}:")
            print(f"      Resolution: {cam['width']}x{cam['height']}")
            print(f"      FPS: {cam['fps']}")
            print()

        print("RECOMMENDED CONFIGURATION:")
        print("-" * 60)
        print("Edit configs/cameras.yaml:\n")
        print("cameras:")

        for cam in available_cameras:
            name = "Laptop Camera" if cam['index'] == 0 else f"USB Camera {cam['index']}"
            print(f"  - camera_id: camera_{cam['index']}")
            print(f"    name: \"{name}\"")
            print(f"    type: \"usb\"")
            print(f"    device_index: {cam['index']}")
            print(f"    resolution: \"{cam['width']}x{cam['height']}\"")
            print(f"    fps: {int(cam['fps']) if cam['fps'] > 0 else 30}")
            print(f"    enabled: true")
            print()

    else:
        print("⚠️  NO CAMERAS FOUND!")
        print("\nTroubleshooting:")
        print("  1. Check camera permissions:")
        print("     Linux: sudo usermod -a -G video $USER (then log out/in)")
        print("     Mac: System Preferences → Security & Privacy → Camera")
        print("     Windows: Settings → Privacy → Camera")
        print()
        print("  2. Ensure camera is not in use by another application")
        print("     (Close Zoom, Skype, Teams, etc.)")
        print()
        print("  3. Verify camera is connected:")
        print("     Linux: ls -l /dev/video*")
        print("     Mac: system_profiler SPCameraDataType")
        print("     Windows: Device Manager → Cameras")
        print()
        print("  4. Try installing camera drivers")
        print()

    print("=" * 60)

    return available_cameras


if __name__ == "__main__":
    # Parse command line arguments
    max_cameras = 5
    if len(sys.argv) > 1:
        try:
            max_cameras = int(sys.argv[1])
        except ValueError:
            print("Usage: python test_cameras.py [max_cameras]")
            print("Example: python test_cameras.py 10")
            sys.exit(1)

    cameras = test_cameras(max_cameras)

    # Exit with status code
    sys.exit(0 if cameras else 1)
