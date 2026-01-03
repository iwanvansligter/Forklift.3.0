#!/usr/bin/env python3
"""
Download Forklift Dataset from Roboflow
"""

from roboflow import Roboflow

print("=" * 70)
print("DOWNLOADING FORKLIFT DATASET FROM ROBOFLOW")
print("=" * 70)

# Initialize Roboflow
rf = Roboflow(api_key="unauthorized")

# Get the project
print("Connecting to Roboflow project...")
project = rf.workspace("railway-wheels-quqpp").project("forklift-onmnx")

# Get version 1
print("Getting dataset version 1...")
version = project.version(1)

# Download dataset in YOLOv8 format
print("Downloading dataset (this may take a few minutes)...")
print("Format: YOLOv8")
print("Destination: dataset/forklift/")
print()

dataset = version.download("yolov8", location="dataset/forklift")

print("\n" + "=" * 70)
print("DOWNLOAD COMPLETE!")
print("=" * 70)
print(f"Dataset downloaded to: dataset/forklift/")
print()
print("Next steps:")
print("  1. Verify dataset:")
print("     python scripts/prepare_dataset.py verify --dataset dataset/forklift")
print()
print("  2. Train model:")
print("     python scripts/train_forklift_model.py --model n --epochs 100 --device cuda")
print()
print("=" * 70)
