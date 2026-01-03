#!/usr/bin/env python3
"""
Convert OBB (Oriented Bounding Box) format to standard YOLO format
Also creates a proper data.yaml for our use case
"""

from pathlib import Path
import shutil

def obb_to_bbox(obb_coords):
    """
    Convert OBB coordinates (8 values) to standard YOLO bbox (4 values)
    OBB: x1 y1 x2 y2 x3 y3 x4 y4 (4 corner points)
    YOLO: x_center y_center width height (normalized)
    """
    # OBB coordinates are 4 corner points
    x1, y1, x2, y2, x3, y3, x4, y4 = obb_coords

    # Find min/max to get bounding box
    x_min = min(x1, x2, x3, x4)
    x_max = max(x1, x2, x3, x4)
    y_min = min(y1, y2, y3, y4)
    y_max = max(y1, y2, y3, y4)

    # Calculate center and dimensions
    x_center = (x_min + x_max) / 2
    y_center = (y_min + y_max) / 2
    width = x_max - x_min
    height = y_max - y_min

    return x_center, y_center, width, height


def convert_label_file(obb_file, yolo_file):
    """Convert a single OBB label file to YOLO format"""
    with open(obb_file, 'r') as f:
        lines = f.readlines()

    converted_lines = []
    for line in lines:
        parts = line.strip().split()
        if len(parts) < 9:  # Should be class_id + 8 coordinates
            continue

        class_id = parts[0]  # Keep same class (we'll change this manually later)
        obb_coords = [float(x) for x in parts[1:9]]

        # Convert to standard bbox
        x_center, y_center, width, height = obb_to_bbox(obb_coords)

        # Write in YOLO format
        converted_line = f"{class_id} {x_center} {y_center} {width} {height}\n"
        converted_lines.append(converted_line)

    # Write converted file
    with open(yolo_file, 'w') as f:
        f.writelines(converted_lines)


def convert_dataset(source_dir, dest_dir):
    """Convert entire OBB dataset to YOLO format"""
    source_dir = Path(source_dir)
    dest_dir = Path(dest_dir)

    print("=" * 70)
    print("CONVERTING OBB DATASET TO YOLO FORMAT")
    print("=" * 70)
    print(f"Source: {source_dir}")
    print(f"Destination: {dest_dir}")
    print()

    # Process train and test sets
    for split in ['train', 'test']:
        print(f"Processing {split} set...")

        source_images = source_dir / split / 'images'
        source_labels = source_dir / split / 'labels'

        dest_images = dest_dir / 'images' / split
        dest_labels = dest_dir / 'labels' / split

        dest_images.mkdir(parents=True, exist_ok=True)
        dest_labels.mkdir(parents=True, exist_ok=True)

        # Copy images
        image_files = list(source_images.glob('*.jpg')) + list(source_images.glob('*.png'))
        print(f"  Copying {len(image_files)} images...")

        for img_file in image_files:
            shutil.copy2(img_file, dest_images / img_file.name)

        # Convert labels
        label_files = list(source_labels.glob('*.txt'))
        print(f"  Converting {len(label_files)} labels...")

        converted_count = 0
        for label_file in label_files:
            dest_label_file = dest_labels / label_file.name
            convert_label_file(label_file, dest_label_file)
            converted_count += 1

            if converted_count % 50 == 0:
                print(f"    Converted {converted_count}/{len(label_files)}", end='\r')

        print(f"    Converted {converted_count}/{len(label_files)}")

    # Create data.yaml
    data_yaml = dest_dir / 'data.yaml'
    yaml_content = """# Forklift Detection Dataset
# Converted from OBB to YOLO format

path: ../dataset/forklift_yolo  # dataset root dir
train: images/train  # train images (relative to 'path')
val: images/test  # use test set as validation
test: images/test  # test images (optional)

# Classes
# Note: This dataset only has generic 'forklift' class
# You'll need to manually relabel as loaded/unloaded or train with single class
names:
  0: forklift

# Number of classes
nc: 1

# TODO: If you want loaded/unloaded classification:
# 1. Use Label Studio to review and relabel images
# 2. Change class 0 to loaded and class 1 to unloaded
# 3. Update nc to 2
"""

    with open(data_yaml, 'w') as f:
        f.write(yaml_content)

    print("\n" + "=" * 70)
    print("CONVERSION COMPLETE!")
    print("=" * 70)
    print(f"Dataset saved to: {dest_dir.absolute()}")
    print(f"\nDataset Statistics:")

    train_images = len(list((dest_dir / 'images' / 'train').glob('*.jpg')))
    test_images = len(list((dest_dir / 'images' / 'test').glob('*.jpg')))
    train_labels = len(list((dest_dir / 'labels' / 'train').glob('*.txt')))
    test_labels = len(list((dest_dir / 'labels' / 'test').glob('*.txt')))

    print(f"  Train images: {train_images}")
    print(f"  Train labels: {train_labels}")
    print(f"  Test images: {test_images}")
    print(f"  Test labels: {test_labels}")
    print()
    print("IMPORTANT:")
    print("  This dataset has only 1 class: 'forklift' (generic)")
    print("  You have 2 options:")
    print()
    print("  Option 1: Train with single forklift class")
    print("    python scripts/train_forklift_model.py --model n --epochs 100")
    print()
    print("  Option 2: Manually relabel for loaded/unloaded (recommended)")
    print("    1. pip install label-studio")
    print("    2. label-studio start")
    print("    3. Import images and existing labels")
    print("    4. Review each image and relabel as:")
    print("       - Class 0: forklift_loaded")
    print("       - Class 1: forklift_unloaded")
    print("    5. Export and update data.yaml")
    print("=" * 70)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Convert OBB dataset to YOLO format')
    parser.add_argument('--source', '-s', type=str,
                       default='dataset/forklift/Forklift.v1i.yolov8-obb',
                       help='Source OBB dataset directory')
    parser.add_argument('--dest', '-d', type=str,
                       default='dataset/forklift_yolo',
                       help='Destination YOLO dataset directory')

    args = parser.parse_args()

    convert_dataset(args.source, args.dest)
