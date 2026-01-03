import os
import shutil
import random
from pathlib import Path

# Set random seed for reproducibility
random.seed(42)

# Dataset paths
base_path = Path(r"C:\Users\iwanv\OneDrive - HAN\Documenten\Han\Minor\Forklift.2.0\dataset\forklift\Forklift.v1i.yolov8-obb")
train_images_path = base_path / "train" / "images"
train_labels_path = base_path / "train" / "labels"

# Create valid directories
valid_images_path = base_path / "valid" / "images"
valid_labels_path = base_path / "valid" / "labels"
valid_images_path.mkdir(parents=True, exist_ok=True)
valid_labels_path.mkdir(parents=True, exist_ok=True)

print("=" * 60)
print("FORKLIFT DATASET SPLIT SCRIPT")
print("=" * 60)

# Collect loaded and unloaded images with their class mapping
loaded_images = list((train_images_path / "Loaded").glob("*.jpg"))
unloaded_images = list((train_images_path / "unloaded").glob("*.jpg"))

print(f"\nDataset Statistics:")
print(f"   Loaded images (class 1): {len(loaded_images)}")
print(f"   Unloaded images (class 0): {len(unloaded_images)}")

# Create mapping: image_path -> new_class_id
# unloaded = 0 (vorken zichtbaar)
# loaded = 1 (vorken niet zichtbaar)
image_class_map = {}
for img in loaded_images:
    image_class_map[img] = 1  # loaded
for img in unloaded_images:
    image_class_map[img] = 0  # unloaded

print(f"   Total images for split: {len(image_class_map)}")

# Perform 80/20 train/validation split with stratification
# Shuffle and split each class separately to maintain class balance
random.shuffle(loaded_images)
random.shuffle(unloaded_images)

# Calculate split points
loaded_split = int(len(loaded_images) * 0.8)
unloaded_split = int(len(unloaded_images) * 0.8)

# Split the images
train_loaded = loaded_images[:loaded_split]
val_loaded = loaded_images[loaded_split:]
train_unloaded = unloaded_images[:unloaded_split]
val_unloaded = unloaded_images[unloaded_split:]

train_imgs = train_loaded + train_unloaded
val_imgs = val_loaded + val_unloaded

print(f"\nTrain/Validation Split (80/20):")
print(f"   Training set: {len(train_imgs)} images")
print(f"   Validation set: {len(val_imgs)} images")
print(f"\n   Train: {len(train_loaded)} loaded, {len(train_unloaded)} unloaded")
print(f"   Valid: {len(val_loaded)} loaded, {len(val_unloaded)} unloaded")

# Function to update label file with new class ID
def update_label_file(label_path, new_class_id):
    """Update the class ID in a YOLO OBB label file"""
    if not label_path.exists():
        return False

    with open(label_path, 'r') as f:
        lines = f.readlines()

    updated_lines = []
    for line in lines:
        parts = line.strip().split()
        if len(parts) >= 9:  # YOLO OBB format: class x1 y1 x2 y2 x3 y3 x4 y4
            parts[0] = str(new_class_id)
            updated_lines.append(' '.join(parts) + '\n')
        else:
            updated_lines.append(line)

    with open(label_path, 'w') as f:
        f.writelines(updated_lines)

    return True

print(f"\nUpdating class IDs in label files...")
# First update all train label files
update_count = 0
for img_path in train_imgs:
    label_filename = img_path.stem + ".txt"
    label_path = train_labels_path / label_filename
    new_class_id = image_class_map[img_path]

    if update_label_file(label_path, new_class_id):
        update_count += 1

print(f"   Updated {update_count} training label files")

print(f"\nMoving validation images and labels...")
# Move validation images and their labels
moved_count = 0
missing_labels = 0
for img_path in val_imgs:
    label_filename = img_path.stem + ".txt"
    label_path = train_labels_path / label_filename
    new_class_id = image_class_map[img_path]

    # Update label file before moving
    if label_path.exists():
        update_label_file(label_path, new_class_id)
    else:
        missing_labels += 1
        print(f"   WARNING: Missing label: {label_filename}")

    # Move image
    if img_path.exists():
        dest_img = valid_images_path / img_path.name
        shutil.move(str(img_path), str(dest_img))

    # Move label
    if label_path.exists():
        dest_label = valid_labels_path / label_filename
        shutil.move(str(label_path), str(dest_label))
        moved_count += 1

print(f"   Moved {moved_count} validation image-label pairs")
if missing_labels > 0:
    print(f"   WARNING: {missing_labels} images had no corresponding label file")

# Clean up empty subfolders if they exist
print(f"\nCleaning up directory structure...")
for subfolder in ["Loaded", "unloaded", "Unknown"]:
    img_subfolder = train_images_path / subfolder
    if img_subfolder.exists():
        remaining = list(img_subfolder.glob("*.jpg"))
        print(f"   {subfolder}: {len(remaining)} images remaining in train")

print("\n" + "=" * 60)
print("DATASET SPLIT COMPLETED SUCCESSFULLY!")
print("=" * 60)
print(f"\nDirectory structure:")
print(f"   train/images: {len(list(train_images_path.rglob('*.jpg')))} images")
print(f"   train/labels: {len(list(train_labels_path.glob('*.txt')))} labels")
print(f"   valid/images: {len(list(valid_images_path.glob('*.jpg')))} images")
print(f"   valid/labels: {len(list(valid_labels_path.glob('*.txt')))} labels")
print("\nNext step: Update data.yaml with new class names!")
