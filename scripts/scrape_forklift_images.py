#!/usr/bin/env python3
"""
Forklift Image Scraper
Downloads forklift images from multiple sources for training dataset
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


class ForkliftImageScraper:
    """Scraper for forklift images from multiple sources"""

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

        # Load existing hashes to avoid duplicates
        self.hash_file = self.output_dir / 'downloaded_hashes.json'
        if self.hash_file.exists():
            with open(self.hash_file, 'r') as f:
                self.downloaded_hashes = set(json.load(f))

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

            # Check aspect ratio (avoid very narrow/wide images)
            aspect_ratio = max(width, height) / min(width, height)
            if aspect_ratio > 3:  # Too narrow or wide
                return False

            return True
        except Exception as e:
            return False

    def download_image(self, url, filename_prefix='forklift'):
        """Download and save an image"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            response = requests.get(url, headers=headers, timeout=10)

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

            # Save image
            extension = self._get_extension(response.headers.get('content-type', ''))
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

    def _get_extension(self, content_type):
        """Get file extension from content type"""
        extensions = {
            'image/jpeg': '.jpg',
            'image/jpg': '.jpg',
            'image/png': '.png',
            'image/webp': '.webp'
        }
        return extensions.get(content_type, '.jpg')

    def scrape_unsplash(self, query, count=50):
        """
        Scrape images from Unsplash (free, high quality)

        Args:
            query: Search query (e.g., 'forklift loaded', 'forklift warehouse')
            count: Number of images to attempt to download
        """
        print(f"\n📸 Scraping Unsplash for: '{query}'")

        # Unsplash API (free tier - requires API key)
        # Alternative: use source.unsplash.com for random images
        base_url = "https://source.unsplash.com/800x600/?"

        for i in range(count):
            url = f"{base_url}{quote(query)}&sig={i}"
            success = self.download_image(url, f"unsplash_{query.replace(' ', '_')}")

            if success:
                print(f"  ✓ Downloaded {self.stats['total_downloaded']}", end='\r')

            time.sleep(0.5)  # Rate limiting

    def scrape_pexels(self, query, count=50):
        """
        Scrape images from Pexels (requires free API key)

        Get API key from: https://www.pexels.com/api/

        Args:
            query: Search query
            count: Number of images
        """
        print(f"\n📸 Scraping Pexels for: '{query}'")
        print("⚠️  Pexels requires an API key. Get one at: https://www.pexels.com/api/")
        print("   Set environment variable: PEXELS_API_KEY")

        import os
        api_key = os.environ.get('PEXELS_API_KEY')

        if not api_key:
            print("❌ PEXELS_API_KEY not set. Skipping Pexels.")
            return

        headers = {
            'Authorization': api_key
        }

        page = 1
        per_page = 80
        downloaded = 0

        while downloaded < count:
            url = f"https://api.pexels.com/v1/search?query={quote(query)}&per_page={per_page}&page={page}"

            try:
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code != 200:
                    break

                data = response.json()
                photos = data.get('photos', [])

                if not photos:
                    break

                for photo in photos:
                    if downloaded >= count:
                        break

                    # Get large image URL
                    img_url = photo['src']['large']
                    success = self.download_image(img_url, f"pexels_{query.replace(' ', '_')}")

                    if success:
                        downloaded += 1
                        print(f"  ✓ Downloaded {downloaded}/{count}", end='\r')

                    time.sleep(0.3)

                page += 1

            except Exception as e:
                print(f"  ❌ Error: {e}")
                break

        print()

    def scrape_pixabay(self, query, count=50):
        """
        Scrape images from Pixabay (requires free API key)

        Get API key from: https://pixabay.com/api/docs/

        Args:
            query: Search query
            count: Number of images
        """
        print(f"\n📸 Scraping Pixabay for: '{query}'")
        print("⚠️  Pixabay requires an API key. Get one at: https://pixabay.com/api/docs/")
        print("   Set environment variable: PIXABAY_API_KEY")

        import os
        api_key = os.environ.get('PIXABAY_API_KEY')

        if not api_key:
            print("❌ PIXABAY_API_KEY not set. Skipping Pixabay.")
            return

        page = 1
        per_page = 200
        downloaded = 0

        while downloaded < count:
            url = f"https://pixabay.com/api/?key={api_key}&q={quote(query)}&image_type=photo&per_page={per_page}&page={page}"

            try:
                response = requests.get(url, timeout=10)
                if response.status_code != 200:
                    break

                data = response.json()
                hits = data.get('hits', [])

                if not hits:
                    break

                for hit in hits:
                    if downloaded >= count:
                        break

                    # Get large image URL
                    img_url = hit['largeImageURL']
                    success = self.download_image(img_url, f"pixabay_{query.replace(' ', '_')}")

                    if success:
                        downloaded += 1
                        print(f"  ✓ Downloaded {downloaded}/{count}", end='\r')

                    time.sleep(0.3)

                page += 1

            except Exception as e:
                print(f"  ❌ Error: {e}")
                break

        print()

    def scrape_flickr(self, query, count=50):
        """
        Scrape images from Flickr (requires free API key)

        Get API key from: https://www.flickr.com/services/api/misc.api_keys.html

        Args:
            query: Search query
            count: Number of images
        """
        print(f"\n📸 Scraping Flickr for: '{query}'")
        print("⚠️  Flickr requires an API key. Get one at: https://www.flickr.com/services/api/")
        print("   Set environment variable: FLICKR_API_KEY")

        import os
        api_key = os.environ.get('FLICKR_API_KEY')

        if not api_key:
            print("❌ FLICKR_API_KEY not set. Skipping Flickr.")
            return

        page = 1
        per_page = 500
        downloaded = 0

        while downloaded < count:
            url = f"https://api.flickr.com/services/rest/?method=flickr.photos.search&api_key={api_key}&text={quote(query)}&per_page={per_page}&page={page}&format=json&nojsoncallback=1"

            try:
                response = requests.get(url, timeout=10)
                if response.status_code != 200:
                    break

                data = response.json()
                photos = data.get('photos', {}).get('photo', [])

                if not photos:
                    break

                for photo in photos:
                    if downloaded >= count:
                        break

                    # Construct image URL
                    img_url = f"https://live.staticflickr.com/{photo['server']}/{photo['id']}_{photo['secret']}_b.jpg"
                    success = self.download_image(img_url, f"flickr_{query.replace(' ', '_')}")

                    if success:
                        downloaded += 1
                        print(f"  ✓ Downloaded {downloaded}/{count}", end='\r')

                    time.sleep(0.3)

                page += 1

            except Exception as e:
                print(f"  ❌ Error: {e}")
                break

        print()

    def print_stats(self):
        """Print download statistics"""
        print("\n" + "=" * 70)
        print("📊 SCRAPING STATISTICS")
        print("=" * 70)
        print(f"   ✓ Total downloaded: {self.stats['total_downloaded']}")
        print(f"   ⊘ Duplicates skipped: {self.stats['duplicates_skipped']}")
        print(f"   ⊘ Too small skipped: {self.stats['too_small_skipped']}")
        print(f"   ✗ Errors: {self.stats['errors']}")
        print("=" * 70)
        print(f"\n💾 Images saved to: {self.output_dir.absolute()}")


def main():
    parser = argparse.ArgumentParser(description='Scrape forklift images for training dataset')
    parser.add_argument('--output', '-o', type=str, default='dataset/forklift/raw_images',
                       help='Output directory for images')
    parser.add_argument('--count', '-c', type=int, default=100,
                       help='Number of images per category')
    parser.add_argument('--min-size', type=int, default=400,
                       help='Minimum image dimension')
    parser.add_argument('--sources', '-s', type=str, nargs='+',
                       default=['unsplash'],
                       choices=['unsplash', 'pexels', 'pixabay', 'flickr', 'all'],
                       help='Image sources to scrape')

    args = parser.parse_args()

    # Expand 'all' to all sources
    if 'all' in args.sources:
        sources = ['unsplash', 'pexels', 'pixabay', 'flickr']
    else:
        sources = args.sources

    print("=" * 70)
    print("🚜 FORKLIFT IMAGE SCRAPER")
    print("=" * 70)
    print(f"Output directory: {args.output}")
    print(f"Images per category: {args.count}")
    print(f"Minimum size: {args.min_size}px")
    print(f"Sources: {', '.join(sources)}")
    print("=" * 70)

    scraper = ForkliftImageScraper(args.output, args.min_size)

    # Search queries for different scenarios
    queries = {
        'loaded': [
            'forklift pallet',
            'forklift warehouse loaded',
            'forklift carrying boxes',
            'heftruck laden',  # Dutch
            'chariot élévateur chargé',  # French
        ],
        'unloaded': [
            'forklift empty warehouse',
            'forklift no load',
            'empty forklift',
            'heftruck leeg',  # Dutch
            'chariot élévateur vide',  # French
        ]
    }

    # Scrape from each source
    for query_type, query_list in queries.items():
        print(f"\n{'='*70}")
        print(f"📦 Searching for: {query_type.upper()} forklifts")
        print(f"{'='*70}")

        for query in query_list:
            images_per_query = args.count // len(query_list)

            if 'unsplash' in sources:
                scraper.scrape_unsplash(query, images_per_query)

            if 'pexels' in sources:
                scraper.scrape_pexels(query, images_per_query)

            if 'pixabay' in sources:
                scraper.scrape_pixabay(query, images_per_query)

            if 'flickr' in sources:
                scraper.scrape_flickr(query, images_per_query)

    # Save hashes and print stats
    scraper.save_hashes()
    scraper.print_stats()

    print("\n" + "=" * 70)
    print("✅ SCRAPING COMPLETE!")
    print("=" * 70)
    print("\n📝 Next Steps:")
    print("   1. Review downloaded images in:", args.output)
    print("   2. Delete any irrelevant images")
    print("   3. Annotate images with Label Studio:")
    print("      label-studio start")
    print("   4. Split dataset:")
    print("      python scripts/prepare_dataset.py split", args.output)
    print("   5. Train model:")
    print("      python scripts/train_forklift_model.py")
    print("=" * 70)


if __name__ == '__main__':
    main()
