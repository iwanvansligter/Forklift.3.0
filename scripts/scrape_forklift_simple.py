#!/usr/bin/env python3
"""
Simple Forklift Image Scraper (No API Keys Required)
Downloads forklift images from free sources
"""

import requests
from pathlib import Path
import time
import hashlib
from urllib.parse import quote
import argparse
from PIL import Image
from io import BytesIO
import json


def download_image(url, output_path, min_size=400):
    """Download and validate an image"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=15, allow_redirects=True)

        if response.status_code != 200:
            return False

        image_data = response.content

        # Validate image
        try:
            img = Image.open(BytesIO(image_data))
            width, height = img.size

            if width < min_size or height < min_size:
                return False

            # Check aspect ratio
            aspect_ratio = max(width, height) / min(width, height)
            if aspect_ratio > 3:
                return False

        except:
            return False

        # Save image
        with open(output_path, 'wb') as f:
            f.write(image_data)

        return True

    except Exception as e:
        return False


def scrape_unsplash_simple(query, output_dir, count=50):
    """
    Scrape from Unsplash using their free random image service
    No API key required!
    """
    print(f"Downloading from Unsplash: '{query}'")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    downloaded = 0
    attempts = 0
    max_attempts = count * 3  # Try up to 3x the count

    while downloaded < count and attempts < max_attempts:
        # Use Unsplash Source API (free, no key needed)
        url = f"https://source.unsplash.com/800x600/?{quote(query)}&sig={attempts}"

        filename = f"unsplash_{query.replace(' ', '_')}_{attempts:04d}.jpg"
        filepath = output_dir / filename

        if download_image(url, filepath):
            downloaded += 1
            print(f"  Downloaded: {downloaded}/{count}", end='\r')
        else:
            # Delete failed file if it exists
            if filepath.exists():
                filepath.unlink()

        attempts += 1
        time.sleep(1)  # Rate limiting

    print(f"\n  Downloaded {downloaded} images successfully")
    return downloaded


def scrape_lorem_picsum(output_dir, count=50, width=800, height=600):
    """
    Download from Lorem Picsum (random images, free)
    Good for testing, but not forklift-specific
    """
    print(f"Downloading random images from Lorem Picsum")

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    downloaded = 0

    for i in range(count):
        url = f"https://picsum.photos/{width}/{height}?random={i}"
        filename = f"picsum_{i:04d}.jpg"
        filepath = output_dir / filename

        if download_image(url, filepath, min_size=400):
            downloaded += 1
            print(f"  Downloaded: {downloaded}/{count}", end='\r')

        time.sleep(0.5)

    print(f"\n  Downloaded {downloaded} images successfully")
    return downloaded


def main():
    parser = argparse.ArgumentParser(description='Simple Forklift Image Scraper (No API Keys)')
    parser.add_argument('--output', '-o', type=str, default='dataset/forklift/raw_images',
                       help='Output directory')
    parser.add_argument('--count', '-c', type=int, default=50,
                       help='Number of images per search term')
    parser.add_argument('--loaded', action='store_true',
                       help='Download loaded forklift images')
    parser.add_argument('--unloaded', action='store_true',
                       help='Download unloaded forklift images')
    parser.add_argument('--all', '-a', action='store_true',
                       help='Download both loaded and unloaded')

    args = parser.parse_args()

    # If no specific type selected, download all
    if not args.loaded and not args.unloaded:
        args.all = True

    print("=" * 70)
    print("SIMPLE FORKLIFT IMAGE SCRAPER")
    print("=" * 70)
    print("Using Unsplash Source (free, no API key needed)")
    print(f"Output: {args.output}")
    print(f"Count per search: {args.count}")
    print("=" * 70)

    total_downloaded = 0

    # Loaded forklift queries
    if args.loaded or args.all:
        print("\nDownloading LOADED forklift images...")
        loaded_queries = [
            'forklift pallet',
            'forklift warehouse',
            'forklift carrying',
        ]

        for query in loaded_queries:
            output_subdir = Path(args.output) / 'loaded'
            count = scrape_unsplash_simple(query, output_subdir, args.count // len(loaded_queries))
            total_downloaded += count
            time.sleep(2)

    # Unloaded forklift queries
    if args.unloaded or args.all:
        print("\nDownloading UNLOADED forklift images...")
        unloaded_queries = [
            'forklift empty',
            'forklift warehouse empty',
            'forklift industrial',
        ]

        for query in unloaded_queries:
            output_subdir = Path(args.output) / 'unloaded'
            count = scrape_unsplash_simple(query, output_subdir, args.count // len(unloaded_queries))
            total_downloaded += count
            time.sleep(2)

    print("\n" + "=" * 70)
    print("RESULTS")
    print("=" * 70)
    print(f"   Total downloaded: {total_downloaded} images")
    print(f"   Saved to: {Path(args.output).absolute()}")
    print("=" * 70)

    print("\nNext Steps:")
    print("   1. Review images in:", args.output)
    print("   2. Delete irrelevant images")
    print("   3. Annotate with Label Studio:")
    print("      pip install label-studio")
    print("      label-studio start")
    print("   4. Train your model:")
    print("      python scripts/train_forklift_model.py")


if __name__ == '__main__':
    main()
