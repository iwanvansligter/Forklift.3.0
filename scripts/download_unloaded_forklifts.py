#!/usr/bin/env python3
"""
Download unloaded forklift images from various sources
Focus on images where the forks are clearly visible (empty/unloaded)
"""

import requests
from pathlib import Path
import time
import hashlib

def download_image(url, output_path):
    """Download an image from URL"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        with open(output_path, 'wb') as f:
            f.write(response.content)

        return True
    except Exception as e:
        print(f"  Failed to download {url}: {e}")
        return False

def download_unloaded_forklifts():
    """Download unloaded forklift images"""

    base_dir = Path(__file__).parent.parent
    output_dir = base_dir / "data" / "knowledge" / "unloaded"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("DOWNLOADING UNLOADED FORKLIFT IMAGES")
    print("=" * 70)
    print(f"\nOutput directory: {output_dir}")

    # List of direct image URLs for unloaded forklifts
    # These are stock photos and public domain images
    image_urls = [
        # Pixabay public domain images
        "https://cdn.pixabay.com/photo/2016/11/29/03/36/forklift-1867107_1280.jpg",
        "https://cdn.pixabay.com/photo/2017/08/01/11/48/forklift-2564201_1280.jpg",
        "https://cdn.pixabay.com/photo/2016/11/18/13/52/forklift-1834689_1280.jpg",
        "https://cdn.pixabay.com/photo/2017/02/28/13/23/forklift-2106051_1280.jpg",
        "https://cdn.pixabay.com/photo/2016/12/29/18/47/forklift-1939600_1280.jpg",

        # Pexels free stock photos
        "https://images.pexels.com/photos/4481258/pexels-photo-4481258.jpeg",
        "https://images.pexels.com/photos/4483774/pexels-photo-4483774.jpeg",
        "https://images.pexels.com/photos/4483610/pexels-photo-4483610.jpeg",

        # Unsplash free photos
        "https://images.unsplash.com/photo-1586528116311-ad8dd3c8310d",
        "https://images.unsplash.com/photo-1591084728795-1149f32d9866",
    ]

    print(f"\nAttempting to download {len(image_urls)} images...")

    successful = 0
    failed = 0

    for idx, url in enumerate(image_urls, 1):
        # Create unique filename from URL hash
        url_hash = hashlib.md5(url.encode()).hexdigest()[:12]
        filename = f"unloaded_forklift_{url_hash}.jpg"
        output_path = output_dir / filename

        if output_path.exists():
            print(f"[{idx}/{len(image_urls)}] Already exists: {filename}")
            successful += 1
            continue

        print(f"[{idx}/{len(image_urls)}] Downloading: {filename}")

        if download_image(url, output_path):
            successful += 1
            print(f"  Success!")
        else:
            failed += 1

        # Be nice to servers
        time.sleep(1)

    print(f"\n{'='*70}")
    print(f"DOWNLOAD COMPLETE")
    print(f"{'='*70}")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Total unloaded images now: {len(list(output_dir.glob('*.jpg')))}")
    print(f"\nNext step: Review images and retrain model")

if __name__ == '__main__':
    download_unloaded_forklifts()
