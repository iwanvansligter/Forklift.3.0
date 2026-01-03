#!/usr/bin/env python3
"""
Dataset Preparation Utilities
Helper scripts to prepare forklift detection dataset
"""

import cv2
from pathlib import Path
import shutil
import random
from typing import List, Tuple
import argparse


def extract_frames_from_video(
    video_path: str,
    output_dir: str,
    interval: int = 30,
    max_frames: int = None,
    resize: Tuple[int, int] = None
):
    """
    Extract frames from video for annotation

    Args:
        video_path: Path to video file
        output_dir: Directory to save frames
        interval: Extract every N frames (30 = 1 frame per second at 30fps)
        max_frames: Maximum number of frames to extract
        resize: Resize frames to (width, height)
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"❌ Error: Cannot open video {video_path}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    print(f"📹 Video: {video_path}")
    print(f"   FPS: {fps}")
    print(f"   Total frames: {total_frames}")
    print(f"   Extracting every {interval} frames")

    frame_count = 0
    saved_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_count % interval == 0:
            if max_frames and saved_count >= max_frames:
                break

            # Resize if specified
            if resize:
                frame = cv2.resize(frame, resize)

            # Save frame
            video_name = Path(video_path).stem
            output_path = output_dir / f"{video_name}_frame_{saved_count:04d}.jpg"
            cv2.imwrite(str(output_path), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
            saved_count += 1

            if saved_count % 10 == 0:
                print(f"   Extracted {saved_count} frames...", end='\r')

        frame_count += 1

    cap.release()
    print(f"\n✅ Extracted {saved_count} frames to {output_dir}")


def split_dataset(
    images_dir: str,
    train_ratio: float = 0.7,
    val_ratio: float = 0.2,
    test_ratio: float = 0.1,
    copy_labels: bool = True
):
    """
    Split images into train/val/test sets

    Args:
        images_dir: Directory containing all images
        train_ratio: Fraction for training (0.7 = 70%)
        val_ratio: Fraction for validation
        test_ratio: Fraction for testing
        copy_labels: Also copy corresponding label files
    """
    images_dir = Path(images_dir)

    # Get all images
    image_files = []
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.JPG', '*.JPEG', '*.PNG']:
        image_files.extend(images_dir.glob(ext))

    if not image_files:
        print(f"❌ No images found in {images_dir}")
        return

    print(f"📁 Found {len(image_files)} images")

    # Shuffle
    random.shuffle(image_files)

    # Calculate splits
    total = len(image_files)
    train_end = int(total * train_ratio)
    val_end = train_end + int(total * val_ratio)

    train_files = image_files[:train_end]
    val_files = image_files[train_end:val_end]
    test_files = image_files[val_end:]

    print(f"\n📊 Split:")
    print(f"   Train: {len(train_files)} ({len(train_files)/total*100:.1f}%)")
    print(f"   Val:   {len(val_files)} ({len(val_files)/total*100:.1f}%)")
    print(f"   Test:  {len(test_files)} ({len(test_files)/total*100:.1f}%)")

    # Create directories
    base_dir = images_dir.parent
    train_img_dir = base_dir / 'images' / 'train'
    val_img_dir = base_dir / 'images' / 'val'
    test_img_dir = base_dir / 'images' / 'test'

    train_img_dir.mkdir(parents=True, exist_ok=True)
    val_img_dir.mkdir(parents=True, exist_ok=True)
    test_img_dir.mkdir(parents=True, exist_ok=True)

    if copy_labels:
        train_lbl_dir = base_dir / 'labels' / 'train'
        val_lbl_dir = base_dir / 'labels' / 'val'
        test_lbl_dir = base_dir / 'labels' / 'test'

        train_lbl_dir.mkdir(parents=True, exist_ok=True)
        val_lbl_dir.mkdir(parents=True, exist_ok=True)
        test_lbl_dir.mkdir(parents=True, exist_ok=True)

    # Copy files
    def copy_files(files, img_dir, lbl_dir=None):
        for img_path in files:
            # Copy image
            shutil.copy2(img_path, img_dir / img_path.name)

            # Copy label if exists
            if lbl_dir:
                lbl_path = img_path.with_suffix('.txt')
                if lbl_path.exists():
                    shutil.copy2(lbl_path, lbl_dir / lbl_path.name)

    print("\n📦 Copying files...")
    copy_files(train_files, train_img_dir, train_lbl_dir if copy_labels else None)
    copy_files(val_files, val_img_dir, val_lbl_dir if copy_labels else None)
    copy_files(test_files, test_img_dir, test_lbl_dir if copy_labels else None)

    print("✅ Dataset split complete!")


def verify_dataset(dataset_dir: str):
    """
    Verify dataset structure and report statistics

    Args:
        dataset_dir: Path to dataset root (contains images/ and labels/)
    """
    dataset_dir = Path(dataset_dir)

    print("=" * 70)
    print("🔍 DATASET VERIFICATION")
    print("=" * 70)

    splits = ['train', 'val', 'test']
    total_images = 0
    total_labels = 0

    for split in splits:
        img_dir = dataset_dir / 'images' / split
        lbl_dir = dataset_dir / 'labels' / split

        if not img_dir.exists():
            print(f"\n⚠️  {split.upper()}: images directory not found")
            continue

        # Count images
        images = list(img_dir.glob('*.jpg')) + list(img_dir.glob('*.png'))
        labels = list(lbl_dir.glob('*.txt')) if lbl_dir.exists() else []

        # Check for missing labels
        missing_labels = []
        for img in images:
            lbl = lbl_dir / f"{img.stem}.txt"
            if not lbl.exists():
                missing_labels.append(img.name)

        # Check for orphaned labels
        orphaned_labels = []
        for lbl in labels:
            img_jpg = img_dir / f"{lbl.stem}.jpg"
            img_png = img_dir / f"{lbl.stem}.png"
            if not img_jpg.exists() and not img_png.exists():
                orphaned_labels.append(lbl.name)

        # Count classes
        class_counts = {0: 0, 1: 0}  # 0=loaded, 1=unloaded
        for lbl in labels:
            with open(lbl, 'r') as f:
                for line in f:
                    parts = line.strip().split()
                    if parts:
                        class_id = int(parts[0])
                        class_counts[class_id] = class_counts.get(class_id, 0) + 1

        print(f"\n📁 {split.upper()}:")
        print(f"   Images: {len(images)}")
        print(f"   Labels: {len(labels)}")
        print(f"   Labeled images: {len(images) - len(missing_labels)}")
        print(f"   Missing labels: {len(missing_labels)}")
        if missing_labels[:3]:
            print(f"      Examples: {', '.join(missing_labels[:3])}")
        print(f"   Orphaned labels: {len(orphaned_labels)}")

        print(f"\n   📊 Class Distribution:")
        print(f"      forklift_loaded: {class_counts.get(0, 0)} instances")
        print(f"      forklift_unloaded: {class_counts.get(1, 0)} instances")

        total_images += len(images)
        total_labels += len(labels)

    print("\n" + "=" * 70)
    print(f"📊 TOTAL: {total_images} images, {total_labels} labels")
    print("=" * 70)

    # Check data.yaml
    data_yaml = dataset_dir / 'data.yaml'
    if data_yaml.exists():
        print(f"\n✅ data.yaml found")
    else:
        print(f"\n⚠️  data.yaml not found - create it before training")

    if total_images == 0:
        print("\n❌ No images found! Add images to dataset/forklift/images/")
    elif total_labels == 0:
        print("\n⚠️  No labels found! Annotate your images before training")
    elif total_images == total_labels:
        print("\n✅ All images are labeled - ready to train!")
    else:
        print(f"\n⚠️  {total_images - total_labels} images need labeling")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Dataset Preparation Tools')
    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Extract frames command
    extract_parser = subparsers.add_parser('extract', help='Extract frames from video')
    extract_parser.add_argument('video', type=str, help='Path to video file')
    extract_parser.add_argument('--output', '-o', type=str, default='dataset/forklift/raw_images',
                               help='Output directory for frames')
    extract_parser.add_argument('--interval', '-i', type=int, default=30,
                               help='Extract every N frames (default: 30)')
    extract_parser.add_argument('--max', '-m', type=int, default=None,
                               help='Maximum frames to extract')
    extract_parser.add_argument('--resize', '-r', type=str, default=None,
                               help='Resize frames (e.g., 1280x720)')

    # Split dataset command
    split_parser = subparsers.add_parser('split', help='Split dataset into train/val/test')
    split_parser.add_argument('images_dir', type=str,
                             help='Directory containing all images')
    split_parser.add_argument('--train', type=float, default=0.7,
                             help='Train ratio (default: 0.7)')
    split_parser.add_argument('--val', type=float, default=0.2,
                             help='Validation ratio (default: 0.2)')
    split_parser.add_argument('--test', type=float, default=0.1,
                             help='Test ratio (default: 0.1)')
    split_parser.add_argument('--no-labels', action='store_true',
                             help='Do not copy label files')

    # Verify dataset command
    verify_parser = subparsers.add_parser('verify', help='Verify dataset structure')
    verify_parser.add_argument('--dataset', '-d', type=str, default='dataset/forklift',
                              help='Dataset directory (default: dataset/forklift)')

    args = parser.parse_args()

    if args.command == 'extract':
        resize = None
        if args.resize:
            w, h = map(int, args.resize.split('x'))
            resize = (w, h)

        extract_frames_from_video(
            args.video,
            args.output,
            interval=args.interval,
            max_frames=args.max,
            resize=resize
        )

    elif args.command == 'split':
        split_dataset(
            args.images_dir,
            train_ratio=args.train,
            val_ratio=args.val,
            test_ratio=args.test,
            copy_labels=not args.no_labels
        )

    elif args.command == 'verify':
        verify_dataset(args.dataset)

    else:
        parser.print_help()
