#!/usr/bin/env python3
"""
Organize forklift dataset into loaded/unloaded/unknown folders
Then create YOLO dataset with proper class labels
"""

import cv2
import shutil
from pathlib import Path
import json

def organize_into_folders():
    """
    Step 1: Organize images from dataset/forklift_yolo into three folders:
    - data/knowledge/loaded (forks NOT visible)
    - data/knowledge/unloaded (forks visible)
    - data/knowledge/unknown (unsure)
    """

    # Create folder structure
    base_dir = Path('data/knowledge')
    loaded_dir = base_dir / 'loaded'
    unloaded_dir = base_dir / 'unloaded'
    unknown_dir = base_dir / 'unknown'

    loaded_dir.mkdir(parents=True, exist_ok=True)
    unloaded_dir.mkdir(parents=True, exist_ok=True)
    unknown_dir.mkdir(parents=True, exist_ok=True)

    # Source images
    source_train = Path('dataset/forklift_yolo/images/train')
    source_test = Path('dataset/forklift_yolo/images/test')

    all_images = list(source_train.glob('*.jpg')) + list(source_test.glob('*.jpg'))

    print("=" * 70)
    print("FORKLIFT IMAGE ORGANIZER")
    print("=" * 70)
    print(f"\nFound {len(all_images)} images to organize")
    print("\nInstructions:")
    print("   L = Loaded (forks NOT visible - blocked by cargo)")
    print("   U = Unloaded (forks visible)")
    print("   ? = Unknown (unsure or bad image)")
    print("   Q = Quit and save progress")
    print("=" * 70)
    print()

    # Progress tracking
    progress_file = base_dir / 'organize_progress.json'
    if progress_file.exists():
        with open(progress_file, 'r') as f:
            processed = set(json.load(f))
        print(f"Resuming: {len(processed)} already organized\n")
    else:
        processed = set()

    stats = {'loaded': 0, 'unloaded': 0, 'unknown': 0}

    for idx, img_path in enumerate(all_images):
        if str(img_path) in processed:
            # Count existing
            if (loaded_dir / img_path.name).exists():
                stats['loaded'] += 1
            elif (unloaded_dir / img_path.name).exists():
                stats['unloaded'] += 1
            elif (unknown_dir / img_path.name).exists():
                stats['unknown'] += 1
            continue

        # Load and show image
        img = cv2.imread(str(img_path))
        if img is None:
            continue

        # Resize for display
        height, width = img.shape[:2]
        if height > 800:
            scale = 800 / height
            img = cv2.resize(img, (int(width * scale), 800))

        # Add info
        info = f"Image {idx+1}/{len(all_images)} | L=Loaded | U=Unloaded | ?=Unknown | Q=Quit"
        cv2.putText(img, info, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.putText(img, img_path.name, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        cv2.imshow('Organize Images', img)

        while True:
            key = cv2.waitKey(0) & 0xFF

            if key == ord('l') or key == ord('L'):
                shutil.copy(img_path, loaded_dir / img_path.name)
                stats['loaded'] += 1
                print(f"[OK] {img_path.name} -> LOADED")
                break
            elif key == ord('u') or key == ord('U'):
                shutil.copy(img_path, unloaded_dir / img_path.name)
                stats['unloaded'] += 1
                print(f"[OK] {img_path.name} -> UNLOADED")
                break
            elif key == ord('?'):
                shutil.copy(img_path, unknown_dir / img_path.name)
                stats['unknown'] += 1
                print(f"[??] {img_path.name} -> UNKNOWN")
                break
            elif key == ord('q') or key == ord('Q'):
                cv2.destroyAllWindows()
                # Save progress
                processed.add(str(img_path))
                with open(progress_file, 'w') as f:
                    json.dump(list(processed), f)
                print(f"\nProgress saved. Processed: {len(processed)}/{len(all_images)}")
                print_stats(stats)
                return

        processed.add(str(img_path))

        # Save progress every 10 images
        if len(processed) % 10 == 0:
            with open(progress_file, 'w') as f:
                json.dump(list(processed), f)

    cv2.destroyAllWindows()
    with open(progress_file, 'w') as f:
        json.dump(list(processed), f)

    print("\nAll images organized!")
    print_stats(stats)

def print_stats(stats):
    print("\n" + "=" * 70)
    print("STATISTICS")
    print("=" * 70)
    print(f"Loaded (forks hidden):     {stats['loaded']}")
    print(f"Unloaded (forks visible):  {stats['unloaded']}")
    print(f"Unknown:                   {stats['unknown']}")
    print(f"Total:                     {sum(stats.values())}")
    print("=" * 70)

def create_yolo_dataset():
    """
    Step 2: Create YOLO dataset from organized folders
    - Copy images and create labels with correct class IDs
    - Class 0: unloaded (forks visible)
    - Class 1: loaded (forks hidden)
    """
    print("\n" + "=" * 70)
    print("CREATING YOLO DATASET")
    print("=" * 70)

    base_dir = Path('data/knowledge')
    output_dir = Path('dataset/forklift_classified')

    # Create output structure
    (output_dir / 'images' / 'train').mkdir(parents=True, exist_ok=True)
    (output_dir / 'images' / 'val').mkdir(parents=True, exist_ok=True)
    (output_dir / 'labels' / 'train').mkdir(parents=True, exist_ok=True)
    (output_dir / 'labels' / 'val').mkdir(parents=True, exist_ok=True)

    # Get images
    loaded_images = list((base_dir / 'loaded').glob('*.jpg'))
    unloaded_images = list((base_dir / 'unloaded').glob('*.jpg'))

    print(f"\nLoaded images:   {len(loaded_images)}")
    print(f"Unloaded images: {len(unloaded_images)}")

    if len(loaded_images) == 0 or len(unloaded_images) == 0:
        print("\n[ERROR] Need both loaded and unloaded images!")
        print("   Run organize_into_folders() first")
        return

    # Create labels for each category
    train_count = 0
    val_count = 0

    for class_id, (class_name, images) in enumerate([('unloaded', unloaded_images), ('loaded', loaded_images)]):
        for idx, img_path in enumerate(images):
            # Split: 80% train, 20% val
            is_train = idx % 5 != 0
            split = 'train' if is_train else 'val'

            # Copy image
            dest_img = output_dir / 'images' / split / img_path.name
            shutil.copy(img_path, dest_img)

            # Create label (full image bounding box with class)
            label_file = output_dir / 'labels' / split / f"{img_path.stem}.txt"
            # YOLO format: class x_center y_center width height (normalized)
            with open(label_file, 'w') as f:
                f.write(f"{class_id} 0.5 0.5 1.0 1.0\n")

            if is_train:
                train_count += 1
            else:
                val_count += 1

    # Create data.yaml
    data_yaml = output_dir / 'data.yaml'
    yaml_content = f"""# Forklift Loaded/Unloaded Dataset
# Based on fork visibility

path: {output_dir.absolute()}
train: images/train
val: images/val

# Classes
names:
  0: forklift_unloaded  # forks visible
  1: forklift_loaded    # forks hidden

nc: 2
"""
    with open(data_yaml, 'w') as f:
        f.write(yaml_content)

    print(f"\n[OK] YOLO dataset created!")
    print(f"   Train: {train_count} images")
    print(f"   Val:   {val_count} images")
    print(f"   Output: {output_dir}")
    print("=" * 70)

if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == '--create-dataset':
        create_yolo_dataset()
    else:
        organize_into_folders()
        print("\nNext step: Run with --create-dataset to create YOLO format")
