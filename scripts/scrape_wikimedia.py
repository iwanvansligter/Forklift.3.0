#!/usr/bin/env python3
"""
Wikimedia Commons Image Scraper for Forklifts
Downloads forklift images from Wikimedia Commons (free, no API key needed)
"""

import requests
from pathlib import Path
import time
import hashlib
from urllib.parse import quote, unquote
import argparse
from PIL import Image
from io import BytesIO
import json


class WikimediaScraper:
    """Scraper for Wikimedia Commons"""

    def __init__(self, output_dir='dataset/forklift/raw_images', min_size=400):
        """
        Initialize scraper

        Args:
            output_dir: Directory to save downloaded images
            min_size: Minimum image dimension (width or height)
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.min_size = min_size
        self.downloaded_hashes = set()
        self.stats = {
            'total_downloaded': 0,
            'duplicates_skipped': 0,
            'too_small_skipped': 0,
            'errors': 0
        }

        # Load existing hashes
        self.hash_file = self.output_dir / 'downloaded_hashes.json'
        if self.hash_file.exists():
            with open(self.hash_file, 'r') as f:
                self.downloaded_hashes = set(json.load(f))

        # Wikimedia API endpoint
        self.api_url = "https://commons.wikimedia.org/w/api.php"

    def save_hashes(self):
        """Save downloaded image hashes"""
        with open(self.hash_file, 'w') as f:
            json.dump(list(self.downloaded_hashes), f, indent=2)

    def get_image_hash(self, image_data):
        """Get hash of image data to detect duplicates"""
        return hashlib.md5(image_data).hexdigest()

    def is_image_valid(self, image_data):
        """Check if image meets quality requirements"""
        try:
            img = Image.open(BytesIO(image_data))
            width, height = img.size

            # Check minimum size
            if width < self.min_size or height < self.min_size:
                self.stats['too_small_skipped'] += 1
                return False

            # Check aspect ratio
            aspect_ratio = max(width, height) / min(width, height)
            if aspect_ratio > 3:
                return False

            return True
        except:
            return False

    def search_images(self, query, limit=50):
        """
        Search for images on Wikimedia Commons

        Args:
            query: Search query
            limit: Max number of results

        Returns:
            List of image URLs
        """
        print(f"Searching Wikimedia Commons for: '{query}'")

        # First, search for file titles
        search_params = {
            'action': 'query',
            'format': 'json',
            'list': 'search',
            'srsearch': query,
            'srnamespace': '6',  # File namespace
            'srlimit': min(limit * 2, 500),  # Get more to account for filtering
            'srprop': 'size'
        }

        try:
            # Step 1: Search for files
            response = requests.get(self.api_url, params=search_params, timeout=30)
            if response.status_code != 200:
                print(f"  Error: HTTP {response.status_code}")
                return []

            data = response.json()

            if 'query' not in data or 'search' not in data['query']:
                print(f"  No results found")
                return []

            search_results = data['query']['search']
            if not search_results:
                print(f"  No results found")
                return []

            # Step 2: Get image info for the files
            titles = [result['title'] for result in search_results[:limit]]

            if not titles:
                return []

            # Get image URLs in batches
            image_urls = []
            batch_size = 50  # Process 50 at a time

            for i in range(0, len(titles), batch_size):
                batch_titles = titles[i:i+batch_size]

                info_params = {
                    'action': 'query',
                    'format': 'json',
                    'titles': '|'.join(batch_titles),
                    'prop': 'imageinfo',
                    'iiprop': 'url|mime|size',
                    'iiurlwidth': 800  # Get 800px width thumbnails
                }

                info_response = requests.get(self.api_url, params=info_params, timeout=30)
                if info_response.status_code != 200:
                    continue

                info_data = info_response.json()

                if 'query' not in info_data or 'pages' not in info_data['query']:
                    continue

                pages = info_data['query']['pages']

                for page_id, page_data in pages.items():
                    if 'imageinfo' not in page_data:
                        continue

                    img_info = page_data['imageinfo'][0]

                    # Only get JPG and PNG
                    mime_type = img_info.get('mime', '')
                    if mime_type not in ['image/jpeg', 'image/png', 'image/jpg']:
                        continue

                    # Prefer thumbnail URL for consistent sizing
                    img_url = img_info.get('thumburl') or img_info.get('url')
                    if img_url:
                        image_urls.append(img_url)

                time.sleep(0.2)  # Small delay between batches

            print(f"  Found {len(image_urls)} images")
            return image_urls

        except Exception as e:
            print(f"  Error searching: {e}")
            return []

    def download_image(self, url, filename_prefix='forklift'):
        """Download and save an image"""
        try:
            headers = {
                'User-Agent': 'ForkliftDetectionBot/1.0 (Educational/Research)'
            }
            response = requests.get(url, headers=headers, timeout=15)

            if response.status_code != 200:
                return False

            image_data = response.content

            # Check for duplicates
            img_hash = self.get_image_hash(image_data)
            if img_hash in self.downloaded_hashes:
                self.stats['duplicates_skipped'] += 1
                return False

            # Validate image
            if not self.is_image_valid(image_data):
                return False

            # Determine extension
            content_type = response.headers.get('content-type', '')
            extension = '.jpg' if 'jpeg' in content_type or 'jpg' in content_type else '.png'

            # Save image
            filename = f"{filename_prefix}_{img_hash[:8]}{extension}"
            filepath = self.output_dir / filename

            with open(filepath, 'wb') as f:
                f.write(image_data)

            # Track hash
            self.downloaded_hashes.add(img_hash)
            self.stats['total_downloaded'] += 1

            return True

        except Exception as e:
            self.stats['errors'] += 1
            return False

    def scrape(self, query, count=50, category=None):
        """
        Scrape images for a query

        Args:
            query: Search query
            count: Number of images to download
            category: Optional output subdirectory
        """
        # Adjust output dir if category specified
        if category:
            output_dir_orig = self.output_dir
            self.output_dir = self.output_dir / category
            self.output_dir.mkdir(parents=True, exist_ok=True)

        # Search for images
        image_urls = self.search_images(query, limit=count * 2)  # Get extra in case some fail

        if not image_urls:
            print(f"  No images found for '{query}'")
            if category:
                self.output_dir = output_dir_orig
            return

        # Download images
        downloaded = 0
        for url in image_urls:
            if downloaded >= count:
                break

            prefix = f"wikimedia_{query.replace(' ', '_')}"
            if self.download_image(url, prefix):
                downloaded += 1
                print(f"  Downloaded: {downloaded}/{count}", end='\r')

            time.sleep(0.5)  # Be nice to Wikimedia servers

        print(f"\n  Successfully downloaded {downloaded} images")

        # Restore output dir
        if category:
            self.output_dir = output_dir_orig

    def print_stats(self):
        """Print download statistics"""
        print("\n" + "=" * 70)
        print("SCRAPING STATISTICS")
        print("=" * 70)
        print(f"   Total downloaded: {self.stats['total_downloaded']}")
        print(f"   Duplicates skipped: {self.stats['duplicates_skipped']}")
        print(f"   Too small skipped: {self.stats['too_small_skipped']}")
        print(f"   Errors: {self.stats['errors']}")
        print("=" * 70)


def main():
    parser = argparse.ArgumentParser(description='Scrape Forklift Images from Wikimedia Commons')
    parser.add_argument('--output', '-o', type=str, default='dataset/forklift/raw_images',
                       help='Output directory for images')
    parser.add_argument('--count', '-c', type=int, default=50,
                       help='Number of images per category')
    parser.add_argument('--min-size', type=int, default=400,
                       help='Minimum image dimension')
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
    print("WIKIMEDIA COMMONS FORKLIFT IMAGE SCRAPER")
    print("=" * 70)
    print("Source: Wikimedia Commons (Free, open-licensed images)")
    print(f"Output: {args.output}")
    print(f"Count per category: {args.count}")
    print(f"Minimum size: {args.min_size}px")
    print("=" * 70)

    scraper = WikimediaScraper(args.output, args.min_size)

    # Search queries
    loaded_queries = [
        'forklift pallet',
        'forklift warehouse',
        'forklift load',
        'forklift carrying',
    ]

    unloaded_queries = [
        'forklift empty',
        'forklift',
        'warehouse forklift',
    ]

    # Download loaded forklifts
    if args.loaded or args.all:
        print("\nDownloading LOADED forklift images...")
        print("-" * 70)

        for query in loaded_queries:
            scraper.scrape(query, count=args.count // len(loaded_queries), category='loaded')
            time.sleep(2)  # Rate limiting between queries

    # Download unloaded forklifts
    if args.unloaded or args.all:
        print("\nDownloading UNLOADED forklift images...")
        print("-" * 70)

        for query in unloaded_queries:
            scraper.scrape(query, count=args.count // len(unloaded_queries), category='unloaded')
            time.sleep(2)

    # Save hashes and print stats
    scraper.save_hashes()
    scraper.print_stats()

    print(f"\nImages saved to: {Path(args.output).absolute()}")
    print("\nNext Steps:")
    print("  1. Review images and delete irrelevant ones")
    print("  2. Annotate with Label Studio:")
    print("     pip install label-studio")
    print("     label-studio start")
    print("  3. Split dataset:")
    print("     python scripts/prepare_dataset.py split", args.output)
    print("  4. Train model:")
    print("     python scripts/train_forklift_model.py")


if __name__ == '__main__':
    main()
