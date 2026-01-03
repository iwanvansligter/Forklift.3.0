"""
YOLOv8-OBB Training Script for Forklift Loaded/Unloaded Detection

This script trains a YOLOv8-OBB (Oriented Bounding Box) model to detect forklifts
and classify them as:
- Class 0: unloaded (vorken zichtbaar)
- Class 1: loaded (vorken niet zichtbaar / bedekt door lading)
"""

from ultralytics import YOLO
from pathlib import Path
import torch

def main():
    print("=" * 70)
    print("FORKLIFT LOADED/UNLOADED DETECTION - YOLOV8-OBB TRAINING")
    print("=" * 70)

    # Check if CUDA is available
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    print(f"\nDevice: {device}")
    if device == 'cuda':
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    # Dataset configuration
    data_yaml = Path(r"C:\Users\iwanv\OneDrive - HAN\Documenten\Han\Minor\Forklift.2.0\dataset\forklift\Forklift.v1i.yolov8-obb\data.yaml")

    if not data_yaml.exists():
        print(f"\nERROR: data.yaml not found at {data_yaml}")
        return

    print(f"\nDataset config: {data_yaml}")

    # Training configuration
    print("\nTraining Configuration:")
    print("  Model: YOLOv8n-OBB (nano - fastest)")
    print("  Task: Oriented Bounding Box Detection")
    print("  Classes: 0=unloaded, 1=loaded")
    print("  Image size: 640x640")
    print("  Batch size: 16")
    print("  Epochs: 100")
    print("  Patience: 20 (early stopping)")

    # Initialize model
    # Options: yolov8n-obb.pt (nano), yolov8s-obb.pt (small), yolov8m-obb.pt (medium)
    model = YOLO('yolov8n-obb.pt')  # Start with pretrained COCO weights

    print("\nStarting training...")
    print("=" * 70)

    # Train the model
    results = model.train(
        data=str(data_yaml),
        epochs=100,
        imgsz=640,
        batch=16,
        device=device,
        patience=20,  # Early stopping after 20 epochs without improvement
        save=True,
        save_period=10,  # Save checkpoint every 10 epochs
        project='runs/forklift',
        name='loaded_unloaded_v1',
        exist_ok=True,
        pretrained=True,
        optimizer='AdamW',
        lr0=0.001,
        lrf=0.01,
        momentum=0.937,
        weight_decay=0.0005,
        warmup_epochs=3,
        warmup_momentum=0.8,
        warmup_bias_lr=0.1,
        box=7.5,  # Box loss weight
        cls=0.5,  # Class loss weight
        dfl=1.5,  # DFL loss weight
        plots=True,
        verbose=True
    )

    print("\n" + "=" * 70)
    print("TRAINING COMPLETED!")
    print("=" * 70)

    # Validate the model
    print("\nValidating model on validation set...")
    metrics = model.val()

    print("\nValidation Metrics:")
    print(f"  mAP50: {metrics.box.map50:.4f}")
    print(f"  mAP50-95: {metrics.box.map:.4f}")

    # Save best model path
    best_model_path = Path(results.save_dir) / "weights" / "best.pt"
    print(f"\nBest model saved to: {best_model_path}")

    print("\nTo use the trained model:")
    print("  from ultralytics import YOLO")
    print(f"  model = YOLO('{best_model_path}')")
    print("  results = model.predict('image.jpg')")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTraining interrupted by user")
    except Exception as e:
        print(f"\n\nERROR during training: {e}")
        import traceback
        traceback.print_exc()
