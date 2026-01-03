#!/usr/bin/env python3
"""
Download Sample Forklift Dataset
Downloads pre-annotated forklift datasets from Roboflow Universe
"""

import argparse
from pathlib import Path


def print_manual_instructions():
    """Print manual download instructions"""
    print("=" * 70)
    print("FORKLIFT DATASET DOWNLOAD INSTRUCTIONS")
    print("=" * 70)
    print("\nOption 1: Roboflow Universe (Recommended - Pre-annotated!)")
    print("-" * 70)
    print("1. Go to: https://universe.roboflow.com/")
    print("2. Search for 'forklift' or 'industrial vehicles'")
    print("3. Choose a dataset (look for 'forklift detection' or similar)")
    print("4. Click 'Download Dataset'")
    print("5. Select format: 'YOLOv8'")
    print("6. Download and extract to: dataset/forklift/")
    print("\nPopular datasets:")
    print("  - Search 'forklift' (multiple datasets available)")
    print("  - Search 'warehouse vehicles'")
    print("  - Search 'industrial equipment'")
    print("\nAdvantage: Images are already annotated!")
    print()

    print("\nOption 2: Kaggle Datasets")
    print("-" * 70)
    print("1. Go to: https://www.kaggle.com/datasets")
    print("2. Search: 'forklift' or 'industrial vehicles' or 'warehouse'")
    print("3. Download dataset")
    print("4. Extract to: dataset/forklift/raw_images/")
    print()

    print("\nOption 3: Google Images (Manual)")
    print("-" * 70)
    print("1. Search Google Images:")
    print("   - 'forklift with pallet'")
    print("   - 'forklift warehouse loaded'")
    print("   - 'empty forklift warehouse'")
    print("2. Use browser extension to download multiple images")
    print("   Recommended: 'Download All Images' extension")
    print("3. Save to: dataset/forklift/raw_images/loaded/")
    print("             dataset/forklift/raw_images/unloaded/")
    print()

    print("\nOption 4: Extract from YouTube Videos")
    print("-" * 70)
    print("1. Download warehouse/forklift videos from YouTube")
    print("2. Extract frames:")
    print("   python scripts/prepare_dataset.py extract video.mp4 --interval 30 --max 300")
    print("3. Review and delete bad frames")
    print("4. Annotate remaining frames")
    print()

    print("\nOption 5: Use Stock Photo Sites")
    print("-" * 70)
    print("Free stock photo sites:")
    print("  - Pexels: https://www.pexels.com/search/forklift/")
    print("  - Pixabay: https://pixabay.com/images/search/forklift/")
    print("  - Unsplash: https://unsplash.com/s/photos/forklift")
    print("\nDownload manually (right-click -> Save As)")
    print("Save to: dataset/forklift/raw_images/")
    print()

    print("=" * 70)
    print("RECOMMENDED WORKFLOW")
    print("=" * 70)
    print("\nFor fastest results:")
    print("1. Start with Roboflow (pre-annotated dataset)")
    print("2. Supplement with manual Google Images downloads")
    print("3. Extract additional frames from YouTube videos")
    print("\nTarget: 200-500 images total (100-250 per class)")
    print("=" * 70)


def check_dataset_structure():
    """Check if dataset directories exist and show status"""
    print("\n" + "=" * 70)
    print("CURRENT DATASET STATUS")
    print("=" * 70)

    dataset_dir = Path('dataset/forklift')

    train_imgs = dataset_dir / 'images' / 'train'
    val_imgs = dataset_dir / 'images' / 'val'
    raw_imgs = dataset_dir / 'raw_images'

    if train_imgs.exists():
        train_count = len(list(train_imgs.glob('*.jpg'))) + len(list(train_imgs.glob('*.png')))
        print(f"Training images: {train_count}")
    else:
        print("Training images: 0 (directory not found)")

    if val_imgs.exists():
        val_count = len(list(val_imgs.glob('*.jpg'))) + len(list(val_imgs.glob('*.png')))
        print(f"Validation images: {val_count}")
    else:
        print("Validation images: 0 (directory not found)")

    if raw_imgs.exists():
        raw_count = len(list(raw_imgs.glob('**/*.jpg'))) + len(list(raw_imgs.glob('**/*.png')))
        print(f"Raw images (unannotated): {raw_count}")
    else:
        print("Raw images: 0 (directory not found)")

    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(description='Forklift Dataset Download Helper')
    parser.add_argument('--check', '-c', action='store_true',
                       help='Check current dataset status')

    args = parser.parse_args()

    if args.check:
        check_dataset_structure()
    else:
        print_manual_instructions()
        check_dataset_structure()

        print("\nAfter downloading images, run:")
        print("  python scripts/prepare_dataset.py verify")


if __name__ == '__main__':
    main()
