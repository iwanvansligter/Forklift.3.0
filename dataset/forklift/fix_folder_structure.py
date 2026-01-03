"""
Fix Folder Structure Script

YOLO expects images and labels to be in parallel flat directories:
- train/images/*.jpg
- train/labels/*.txt

But currently we have:
- train/images/Loaded/*.jpg
- train/labels/*.txt (flat)

This script moves all images from subfolders to the parent images folder.
"""

from pathlib import Path
import shutil

def fix_folder_structure():
    base_path = Path(r"C:\Users\iwanv\OneDrive - HAN\Documenten\Han\Minor\Forklift.2.0\dataset\forklift\Forklift.v1i.yolov8-obb")

    print("=" * 70)
    print("FIXING FOLDER STRUCTURE FOR YOLO")
    print("=" * 70)

    # Fix train folder
    train_images = base_path / "train" / "images"
    print(f"\nProcessing: {train_images}")

    for subfolder in ["Loaded", "unloaded", "Unknown"]:
        subfolder_path = train_images / subfolder
        if subfolder_path.exists():
            images = list(subfolder_path.glob("*.jpg"))
            print(f"\n  Moving {len(images)} images from {subfolder}/")

            for img in images:
                dest = train_images / img.name
                if not dest.exists():
                    shutil.move(str(img), str(dest))
                    print(f"    Moved: {img.name}")
                else:
                    print(f"    Skip (exists): {img.name}")

            # Remove empty subfolder
            if not list(subfolder_path.glob("*")):
                subfolder_path.rmdir()
                print(f"  Removed empty folder: {subfolder}/")

    # Count final structure
    train_img_count = len(list(train_images.glob("*.jpg")))
    train_lbl_count = len(list((base_path / "train" / "labels").glob("*.txt")))

    valid_img_count = len(list((base_path / "valid" / "images").glob("*.jpg")))
    valid_lbl_count = len(list((base_path / "valid" / "labels").glob("*.txt")))

    print("\n" + "=" * 70)
    print("FOLDER STRUCTURE FIXED!")
    print("=" * 70)
    print(f"\nFinal structure:")
    print(f"  train/images: {train_img_count} images")
    print(f"  train/labels: {train_lbl_count} labels")
    print(f"  valid/images: {valid_img_count} images")
    print(f"  valid/labels: {valid_lbl_count} labels")

    if train_img_count != train_lbl_count:
        print(f"\n  WARNING: {train_img_count - train_lbl_count} training images without labels")

    if valid_img_count != valid_lbl_count:
        print(f"  WARNING: {valid_img_count - valid_lbl_count} validation images without labels")

    print("\nReady for training!")

if __name__ == "__main__":
    fix_folder_structure()
