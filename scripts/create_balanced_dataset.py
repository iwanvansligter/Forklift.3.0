#!/usr/bin/env python3
"""
Create Balanced YOLO Dataset from Organized Images
Takes images from data/knowledge/loaded and data/knowledge/unloaded
and creates a proper YOLO format dataset with correct class labels
"""

from pathlib import Path
import shutil
import random
import yaml

def convert_obb_to_yolo_box(obb_coords):
    """
    Convert OBB coordinates to YOLO bounding box format
    OBB has 8 coords (x1 y1 x2 y2 x3 y3 x4 y4)
    YOLO needs (x_center y_center width height) - all normalized 0-1
    """
    # OBB coords are already normalized
    x_coords = [obb_coords[i] for i in range(0, 8, 2)]
    y_coords = [obb_coords[i] for i in range(1, 8, 2)]

    # Get bounding box
    x_min = min(x_coords)
    x_max = max(x_coords)
    y_min = min(y_coords)
    y_max = max(y_coords)

    # Calculate center and dimensions
    x_center = (x_min + x_max) / 2
    y_center = (y_min + y_max) / 2
    width = x_max - x_min
    height = y_max - y_min

    return x_center, y_center, width, height

def find_original_label(image_name, original_dataset_path):
    """Find the original OBB label file for an image"""
    label_name = image_name.replace('.jpg', '.txt').replace('.png', '.txt')

    # Search in all label directories
    for label_dir in original_dataset_path.rglob('labels'):
        label_path = label_dir / label_name
        if label_path.exists():
            return label_path

    return None

def create_balanced_dataset():
    """Create new balanced dataset from organized images"""

    # Paths
    base_dir = Path(__file__).parent.parent
    loaded_dir = base_dir / "data" / "knowledge" / "loaded"
    unloaded_dir = base_dir / "data" / "knowledge" / "unloaded"
    original_dataset = base_dir / "dataset" / "forklift" / "Forklift.v1i.yolov8-obb"

    output_dir = base_dir / "dataset" / "forklift_balanced"

    print("=" * 70)
    print("CREATING BALANCED YOLO DATASET")
    print("=" * 70)

    # Count images
    loaded_images = list(loaded_dir.glob("*.jpg")) + list(loaded_dir.glob("*.png")) + list(loaded_dir.glob("*.jpeg"))
    unloaded_images = list(unloaded_dir.glob("*.jpg")) + list(unloaded_dir.glob("*.png")) + list(unloaded_dir.glob("*.jpeg"))

    print(f"\nSource images:")
    print(f"  Loaded (class 1):   {len(loaded_images)} images")
    print(f"  Unloaded (class 0): {len(unloaded_images)} images")
    print(f"  Total:              {len(loaded_images) + len(unloaded_images)} images")

    # Shuffle for random split
    random.seed(42)
    random.shuffle(loaded_images)
    random.shuffle(unloaded_images)

    # Split 80/20 train/val
    train_ratio = 0.8

    loaded_split = int(len(loaded_images) * train_ratio)
    unloaded_split = int(len(unloaded_images) * train_ratio)

    train_loaded = loaded_images[:loaded_split]
    val_loaded = loaded_images[loaded_split:]

    train_unloaded = unloaded_images[:unloaded_split]
    val_unloaded = unloaded_images[unloaded_split:]

    print(f"\nDataset split:")
    print(f"  Train: {len(train_loaded) + len(train_unloaded)} images")
    print(f"    - Loaded:   {len(train_loaded)}")
    print(f"    - Unloaded: {len(train_unloaded)}")
    print(f"  Val:   {len(val_loaded) + len(val_unloaded)} images")
    print(f"    - Loaded:   {len(val_loaded)}")
    print(f"    - Unloaded: {len(val_unloaded)}")

    # Create directories
    for split in ['train', 'val']:
        (output_dir / 'images' / split).mkdir(parents=True, exist_ok=True)
        (output_dir / 'labels' / split).mkdir(parents=True, exist_ok=True)

    # Process images
    def process_images(image_list, split, target_class):
        """Copy images and create/convert labels"""
        success = 0
        no_label = 0

        for img_path in image_list:
            # Copy image
            dst_img = output_dir / 'images' / split / img_path.name
            shutil.copy2(img_path, dst_img)

            # Find and convert label
            original_label = find_original_label(img_path.name, original_dataset)
            dst_label = output_dir / 'labels' / split / img_path.with_suffix('.txt').name

            if original_label and original_label.exists():
                # Read OBB label and convert to YOLO
                with open(original_label, 'r') as f:
                    lines = f.readlines()

                with open(dst_label, 'w') as f:
                    for line in lines:
                        parts = line.strip().split()
                        if len(parts) >= 9:  # OBB format: class x1 y1 x2 y2 x3 y3 x4 y4
                            obb_coords = [float(x) for x in parts[1:9]]
                            x_center, y_center, width, height = convert_obb_to_yolo_box(obb_coords)

                            # Write with correct class (0=unloaded, 1=loaded)
                            f.write(f"{target_class} {x_center} {y_center} {width} {height}\n")

                success += 1
            else:
                # No existing label - create default full-image bounding box
                # This assumes the forklift takes up most of the image
                with open(dst_label, 'w') as f:
                    # YOLO format: class x_center y_center width height (all 0-1 normalized)
                    # Full image box centered at 0.5, 0.5 with 0.9 width/height
                    f.write(f"{target_class} 0.5 0.5 0.9 0.9\n")

                success += 1
                no_label += 1

        return success, no_label

    print(f"\nProcessing images...")

    # Process train
    print(f"  Train set...")
    train_loaded_ok, train_loaded_missing = process_images(train_loaded, 'train', 1)
    train_unloaded_ok, train_unloaded_missing = process_images(train_unloaded, 'train', 0)

    # Process val
    print(f"  Val set...")
    val_loaded_ok, val_loaded_missing = process_images(val_loaded, 'val', 1)
    val_unloaded_ok, val_unloaded_missing = process_images(val_unloaded, 'val', 0)

    # Summary
    print(f"\nResults:")
    print(f"  Train: {train_loaded_ok + train_unloaded_ok} labeled, {train_loaded_missing + train_unloaded_missing} missing labels")
    print(f"  Val:   {val_loaded_ok + val_unloaded_ok} labeled, {val_loaded_missing + val_unloaded_missing} missing labels")

    # Create data.yaml
    data_yaml = {
        'path': str(output_dir.relative_to(base_dir)),
        'train': 'images/train',
        'val': 'images/val',
        'names': {
            0: 'forklift_unloaded',  # forks visible
            1: 'forklift_loaded'      # forks hidden
        },
        'nc': 2
    }

    yaml_path = output_dir / 'data.yaml'
    with open(yaml_path, 'w') as f:
        yaml.dump(data_yaml, f, default_flow_style=False, sort_keys=False)

    print(f"\nCreated data.yaml at {yaml_path}")
    print(f"\n{'='*70}")
    print(f"DATASET READY!")
    print(f"{'='*70}")
    print(f"\nDataset location: {output_dir}")
    print(f"Data config: {yaml_path}")
    print(f"\nTo train:")
    print(f"  python scripts/train_forklift_model.py")

if __name__ == '__main__':
    create_balanced_dataset()
