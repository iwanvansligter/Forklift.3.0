#!/usr/bin/env python3
"""
Import images into the knowledge base.

This script helps you import labeled forklift images into the knowledge base
for model training and evaluation.
"""

import argparse
import os
import shutil
from pathlib import Path
from datetime import datetime


def import_images(source_dir, label, forklift_id=None, dry_run=False):
    """
    Import images from source directory to knowledge base.

    Args:
        source_dir: Directory containing images to import
        label: Label for images (loaded, unloaded, unknown, difficult)
        forklift_id: Forklift ID (optional, defaults to UNKNOWN)
        dry_run: If True, only print what would be done
    """
    # Validate label
    valid_labels = ['loaded', 'unloaded', 'unknown', 'difficult']
    if label not in valid_labels:
        print(f"❌ Invalid label: {label}")
        print(f"   Valid labels: {', '.join(valid_labels)}")
        return 1

    # Set default forklift ID
    if not forklift_id:
        forklift_id = "UNKNOWN"

    # Get project root
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    knowledge_dir = project_root / "data" / "knowledge" / label

    # Create destination directory
    if not dry_run:
        knowledge_dir.mkdir(parents=True, exist_ok=True)

    # Get source directory
    source_path = Path(source_dir)
    if not source_path.exists():
        print(f"❌ Source directory not found: {source_dir}")
        return 1

    # Find all image files
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
    image_files = []
    for ext in image_extensions:
        image_files.extend(source_path.glob(f"*{ext}"))
        image_files.extend(source_path.glob(f"*{ext.upper()}"))

    if not image_files:
        print(f"⚠️  No images found in {source_dir}")
        print(f"   Looking for: {', '.join(image_extensions)}")
        return 1

    # Import images
    print(f"{'[DRY RUN] ' if dry_run else ''}Importing {len(image_files)} images...")
    print(f"  From: {source_dir}")
    print(f"  To: {knowledge_dir}")
    print(f"  Label: {label}")
    print(f"  Forklift ID: {forklift_id}")
    print()

    imported = 0
    skipped = 0

    for img_file in image_files:
        # Generate new filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_name = img_file.stem
        extension = img_file.suffix.lower()

        # Format: <forklift_id>_<timestamp>_manual_<original>.jpg
        new_filename = f"{forklift_id}_{timestamp}_{imported:04d}_manual_{original_name}{extension}"
        dest_path = knowledge_dir / new_filename

        # Check if file already exists
        if dest_path.exists():
            print(f"⚠️  SKIP (exists): {img_file.name}")
            skipped += 1
            continue

        # Copy file
        if dry_run:
            print(f"✓  WOULD COPY: {img_file.name} → {new_filename}")
        else:
            try:
                shutil.copy2(img_file, dest_path)
                print(f"✓  IMPORTED: {img_file.name} → {new_filename}")
                imported += 1
            except Exception as e:
                print(f"❌ FAILED: {img_file.name} - {e}")
                skipped += 1

    # Summary
    print()
    print("=" * 60)
    print("IMPORT SUMMARY")
    print("=" * 60)
    print(f"Total images found: {len(image_files)}")
    print(f"Successfully imported: {imported}")
    print(f"Skipped: {skipped}")
    print()

    if not dry_run and imported > 0:
        print(f"✅ Images imported to: {knowledge_dir}")
        print()
        print("Next steps:")
        print(f"  1. Review images in {knowledge_dir}")
        print(f"  2. Update metadata: python scripts/update_knowledge_metadata.py")
        print(f"  3. Retrain models when you have enough data (1000+ images)")
    elif dry_run:
        print("This was a dry run. Use --execute to actually import images.")

    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Import images into knowledge base",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Import empty forklift images
  python import_knowledge.py --source ~/Downloads/empty_forklifts/ --label unloaded

  # Import with specific forklift ID
  python import_knowledge.py --source ./images/ --label loaded --forklift-id FL-001

  # Dry run (preview what would be imported)
  python import_knowledge.py --source ./images/ --label unloaded --dry-run
        """
    )

    parser.add_argument(
        '--source', '-s',
        required=True,
        help='Source directory containing images to import'
    )

    parser.add_argument(
        '--label', '-l',
        required=True,
        choices=['loaded', 'unloaded', 'unknown', 'difficult'],
        help='Label for the images'
    )

    parser.add_argument(
        '--forklift-id', '-f',
        default='UNKNOWN',
        help='Forklift ID (default: UNKNOWN)'
    )

    parser.add_argument(
        '--dry-run', '-d',
        action='store_true',
        help='Preview import without copying files'
    )

    args = parser.parse_args()

    return import_images(
        source_dir=args.source,
        label=args.label,
        forklift_id=args.forklift_id,
        dry_run=args.dry_run
    )


if __name__ == "__main__":
    exit(main())
