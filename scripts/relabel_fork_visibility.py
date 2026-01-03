#!/usr/bin/env python3
"""
Fork Visibility Labeling Tool
Quickly relabel forklift images based on whether forks are visible

Classification Rules:
- Press 'U' (Unloaded): Forks are VISIBLE
- Press 'L' (Loaded): Forks are HIDDEN/BLOCKED by cargo
- Press 'S' (Skip): Unsure or bad image
- Press 'Q' (Quit): Save and exit
"""

import cv2
from pathlib import Path
import shutil
import json
from datetime import datetime

class ForkVisibilityLabeler:
    def __init__(self, dataset_path='dataset/forklift_yolo'):
        self.dataset_path = Path(dataset_path)
        self.images_dir = self.dataset_path / 'images' / 'train'
        self.labels_dir = self.dataset_path / 'labels' / 'train'

        # Get all images
        self.images = sorted(list(self.images_dir.glob('*.jpg')) + list(self.images_dir.glob('*.png')))
        self.current_index = 0

        # Statistics
        self.stats = {
            'total': len(self.images),
            'unloaded': 0,  # forks visible
            'loaded': 0,    # forks hidden
            'skipped': 0,
            'labeled': 0
        }

        # Progress file
        self.progress_file = self.dataset_path / 'labeling_progress.json'
        self.load_progress()

    def load_progress(self):
        """Load previous labeling progress"""
        if self.progress_file.exists():
            with open(self.progress_file, 'r') as f:
                data = json.load(f)
                self.current_index = data.get('current_index', 0)
                self.stats.update(data.get('stats', {}))
                print(f"📂 Loaded progress: Starting from image {self.current_index + 1}/{self.stats['total']}")

    def save_progress(self):
        """Save current labeling progress"""
        data = {
            'current_index': self.current_index,
            'stats': self.stats,
            'last_updated': datetime.now().isoformat()
        }
        with open(self.progress_file, 'w') as f:
            json.dump(data, f, indent=2)

    def update_label(self, image_path, class_id):
        """Update the label file with new class (0=unloaded, 1=loaded)"""
        # Get corresponding label file
        label_file = self.labels_dir / f"{image_path.stem}.txt"

        if not label_file.exists():
            print(f"⚠️  Warning: No label file for {image_path.name}")
            return False

        # Read and update class ID
        with open(label_file, 'r') as f:
            lines = f.readlines()

        updated_lines = []
        for line in lines:
            parts = line.strip().split()
            if len(parts) >= 5:
                # Update class ID but keep bounding box coordinates
                parts[0] = str(class_id)
                updated_lines.append(' '.join(parts))

        # Write updated labels
        with open(label_file, 'w') as f:
            f.write('\n'.join(updated_lines) + '\n')

        return True

    def show_instructions(self):
        """Display instructions"""
        print("=" * 70)
        print("🚜 FORK VISIBILITY LABELING TOOL")
        print("=" * 70)
        print("\n📋 CLASSIFICATION RULES:")
        print("   - Forks VISIBLE → Press 'U' (Unloaded)")
        print("   - Forks HIDDEN by cargo → Press 'L' (Loaded)")
        print("   - Unsure or bad image → Press 'S' (Skip)")
        print("   - Save and exit → Press 'Q' (Quit)")
        print("\n💡 TIP: Look carefully at the forklift's forks!")
        print("   If you can see the metal forks, it's empty (unloaded)")
        print("   If cargo is blocking the forks, it's loaded")
        print("=" * 70)
        print()

    def run(self):
        """Main labeling loop"""
        self.show_instructions()

        if self.current_index >= len(self.images):
            print("✅ All images have been labeled!")
            self.show_stats()
            return

        while self.current_index < len(self.images):
            image_path = self.images[self.current_index]

            # Load and display image
            img = cv2.imread(str(image_path))
            if img is None:
                print(f"❌ Could not load {image_path.name}, skipping...")
                self.current_index += 1
                continue

            # Resize for display if too large
            height, width = img.shape[:2]
            max_height = 800
            if height > max_height:
                scale = max_height / height
                new_width = int(width * scale)
                img = cv2.resize(img, (new_width, max_height))

            # Add info overlay
            info_text = f"Image {self.current_index + 1}/{self.stats['total']} | U=Unloaded | L=Loaded | S=Skip | Q=Quit"
            cv2.putText(img, info_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            filename_text = f"{image_path.name}"
            cv2.putText(img, filename_text, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)

            # Show image
            cv2.imshow('Fork Visibility Labeling', img)

            # Wait for keypress
            key = cv2.waitKey(0) & 0xFF

            if key == ord('q') or key == ord('Q'):
                print("\n💾 Saving progress and quitting...")
                self.save_progress()
                self.show_stats()
                break

            elif key == ord('u') or key == ord('U'):
                # Unloaded - forks visible (class 0)
                if self.update_label(image_path, 0):
                    self.stats['unloaded'] += 1
                    self.stats['labeled'] += 1
                    print(f"✅ {image_path.name} → UNLOADED (forks visible)")
                    self.current_index += 1

            elif key == ord('l') or key == ord('L'):
                # Loaded - forks hidden (class 1)
                if self.update_label(image_path, 1):
                    self.stats['loaded'] += 1
                    self.stats['labeled'] += 1
                    print(f"✅ {image_path.name} → LOADED (forks hidden)")
                    self.current_index += 1

            elif key == ord('s') or key == ord('S'):
                # Skip this image
                self.stats['skipped'] += 1
                print(f"⏭️  Skipped {image_path.name}")
                self.current_index += 1

            elif key == ord('b') or key == ord('B'):
                # Go back to previous image
                if self.current_index > 0:
                    self.current_index -= 1
                    print(f"⏮️  Going back to previous image")

            # Save progress every 10 images
            if self.current_index % 10 == 0:
                self.save_progress()

        cv2.destroyAllWindows()
        self.save_progress()

        if self.current_index >= len(self.images):
            print("\n🎉 Labeling complete!")

    def show_stats(self):
        """Show labeling statistics"""
        print("\n" + "=" * 70)
        print("📊 LABELING STATISTICS")
        print("=" * 70)
        print(f"Total images:        {self.stats['total']}")
        print(f"Labeled:             {self.stats['labeled']}")
        print(f"  - Unloaded (forks visible):  {self.stats['unloaded']}")
        print(f"  - Loaded (forks hidden):     {self.stats['loaded']}")
        print(f"Skipped:             {self.stats['skipped']}")
        print(f"Remaining:           {self.stats['total'] - self.current_index}")

        if self.stats['labeled'] > 0:
            unloaded_pct = (self.stats['unloaded'] / self.stats['labeled']) * 100
            loaded_pct = (self.stats['loaded'] / self.stats['labeled']) * 100
            print(f"\nDistribution:")
            print(f"  - Unloaded: {unloaded_pct:.1f}%")
            print(f"  - Loaded:   {loaded_pct:.1f}%")
        print("=" * 70)

if __name__ == '__main__':
    labeler = ForkVisibilityLabeler()
    labeler.run()
