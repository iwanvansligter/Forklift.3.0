#!/usr/bin/env python3
"""
Forklift Detection Model Training Script
Trains a custom YOLOv8 model to detect forklifts and classify LOADED/UNLOADED status
"""

from ultralytics import YOLO
import torch
from pathlib import Path
import yaml
import argparse
from datetime import datetime

def train_forklift_model(
    model_size='n',  # n, s, m, l, x (nano to xlarge)
    epochs=100,
    batch_size=16,
    img_size=640,
    device='cpu',
    resume=False,
    pretrained=True
):
    """
    Train YOLOv8 model for forklift detection

    Args:
        model_size: Model size (n=nano, s=small, m=medium, l=large, x=xlarge)
        epochs: Number of training epochs
        batch_size: Batch size for training
        img_size: Image size for training
        device: Device to train on ('cpu' or 'cuda' or '0' for GPU 0)
        resume: Resume from last checkpoint
        pretrained: Use pretrained COCO weights
    """

    print("=" * 70)
    print("🚜 FORKLIFT DETECTION MODEL TRAINING")
    print("=" * 70)

    # Check if CUDA is available
    if device == 'cuda' or device.startswith('cuda'):
        if torch.cuda.is_available():
            print(f"✅ GPU Available: {torch.cuda.get_device_name(0)}")
            print(f"   CUDA Version: {torch.version.cuda}")
            print(f"   Memory: {torch.cuda.get_device_properties(0).total_memory / 1e9:.2f} GB")
        else:
            print("⚠️  CUDA not available, switching to CPU")
            device = 'cpu'
    else:
        print("ℹ️  Training on CPU (GPU recommended for faster training)")

    # Load model
    model_name = f'yolov8{model_size}.pt'
    print(f"\n📦 Loading model: {model_name}")

    if pretrained:
        print("   Using pretrained COCO weights (recommended)")
        model = YOLO(model_name)
    else:
        print("   Training from scratch (not recommended)")
        model = YOLO(f'yolov8{model_size}.yaml')

    # Dataset configuration
    data_yaml = Path('dataset/forklift_balanced/data.yaml')
    if not data_yaml.exists():
        print(f"❌ Dataset configuration not found: {data_yaml}")
        print("   Please create the dataset first!")
        return None

    print(f"\n📊 Dataset: {data_yaml.absolute()}")

    # Load dataset info
    with open(data_yaml) as f:
        data_config = yaml.safe_load(f)

    print(f"   Classes: {data_config['names']}")
    print(f"   Number of classes: {data_config['nc']}")

    # Check if training images exist
    train_images = Path(data_config['path']) / data_config['train']
    val_images = Path(data_config['path']) / data_config['val']

    train_count = len(list(train_images.glob('*.jpg'))) + len(list(train_images.glob('*.png')))
    val_count = len(list(val_images.glob('*.jpg'))) + len(list(val_images.glob('*.png')))

    print(f"\n📁 Dataset Statistics:")
    print(f"   Training images: {train_count}")
    print(f"   Validation images: {val_count}")

    if train_count == 0:
        print("\n⚠️  WARNING: No training images found!")
        print("   Please add annotated images to dataset/forklift_yolo/images/train/")
        print("   See TRAINING_GUIDE.md for instructions")
        return None

    # Training configuration
    print(f"\n⚙️  Training Configuration:")
    print(f"   Epochs: {epochs}")
    print(f"   Batch size: {batch_size}")
    print(f"   Image size: {img_size}x{img_size}")
    print(f"   Device: {device}")
    print(f"   Model size: {model_size} ({model_name})")

    # Create output directory
    output_dir = Path('runs/train')
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n🚀 Starting training...")
    print(f"   Output directory: {output_dir}")
    print(f"   Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # Train the model
    results = model.train(
        data=str(data_yaml),
        epochs=epochs,
        imgsz=img_size,
        batch=batch_size,
        device=device,
        project='runs/train',
        name=f'forklift_detector_{model_size}',
        exist_ok=True,
        resume=resume,
        patience=50,  # Early stopping patience
        save=True,
        save_period=10,  # Save checkpoint every 10 epochs
        cache=False,  # Cache images for faster training (use True if enough RAM)

        # Augmentation
        degrees=10.0,  # Image rotation
        translate=0.1,  # Image translation
        scale=0.5,  # Image scale
        shear=0.0,  # Image shear
        perspective=0.0,  # Image perspective
        flipud=0.0,  # Vertical flip probability
        fliplr=0.5,  # Horizontal flip probability (50%)
        mosaic=1.0,  # Mosaic augmentation
        mixup=0.0,  # Mixup augmentation

        # Hyperparameters
        lr0=0.01,  # Initial learning rate
        lrf=0.01,  # Final learning rate
        momentum=0.937,
        weight_decay=0.0005,
        warmup_epochs=3.0,
        warmup_momentum=0.8,
        warmup_bias_lr=0.1,

        # Validation
        val=True,
        plots=True,  # Save plots
        verbose=True
    )

    print("\n" + "=" * 70)
    print("✅ TRAINING COMPLETE!")
    print("=" * 70)

    # Get best model path
    best_model = Path(results.save_dir) / 'weights' / 'best.pt'
    last_model = Path(results.save_dir) / 'weights' / 'last.pt'

    print(f"\n📦 Trained Models:")
    print(f"   Best model: {best_model}")
    print(f"   Last checkpoint: {last_model}")

    # Metrics
    print(f"\n📊 Training Results:")
    if hasattr(results, 'results_dict'):
        metrics = results.results_dict
        print(f"   mAP50: {metrics.get('metrics/mAP50(B)', 'N/A')}")
        print(f"   mAP50-95: {metrics.get('metrics/mAP50-95(B)', 'N/A')}")
        print(f"   Precision: {metrics.get('metrics/precision(B)', 'N/A')}")
        print(f"   Recall: {metrics.get('metrics/recall(B)', 'N/A')}")

    print(f"\n💾 To use this model in your system:")
    print(f"   1. Copy the best model:")
    print(f"      cp {best_model} models/forklift_detector_custom.pt")
    print(f"   2. Update your detection script to use the new model")

    return results


def validate_model(model_path, data_yaml='dataset/forklift/data.yaml'):
    """Validate trained model on test/validation set"""
    print("=" * 70)
    print("🔍 MODEL VALIDATION")
    print("=" * 70)

    model = YOLO(model_path)
    results = model.val(data=data_yaml)

    print(f"\n📊 Validation Results:")
    print(f"   mAP50: {results.box.map50:.4f}")
    print(f"   mAP50-95: {results.box.map:.4f}")
    print(f"   Precision: {results.box.mp:.4f}")
    print(f"   Recall: {results.box.mr:.4f}")

    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Train Forklift Detection Model')
    parser.add_argument('--model', '-m', type=str, default='n',
                       choices=['n', 's', 'm', 'l', 'x'],
                       help='Model size (n=nano, s=small, m=medium, l=large, x=xlarge)')
    parser.add_argument('--epochs', '-e', type=int, default=100,
                       help='Number of training epochs')
    parser.add_argument('--batch', '-b', type=int, default=16,
                       help='Batch size')
    parser.add_argument('--img-size', '-i', type=int, default=640,
                       help='Image size for training')
    parser.add_argument('--device', '-d', type=str, default='cpu',
                       help='Device to use (cpu, cuda, 0, 1, etc.)')
    parser.add_argument('--resume', '-r', action='store_true',
                       help='Resume from last checkpoint')
    parser.add_argument('--scratch', action='store_true',
                       help='Train from scratch (not recommended)')
    parser.add_argument('--validate', '-v', type=str, default=None,
                       help='Validate model (provide path to .pt file)')

    args = parser.parse_args()

    if args.validate:
        validate_model(args.validate)
    else:
        train_forklift_model(
            model_size=args.model,
            epochs=args.epochs,
            batch_size=args.batch,
            img_size=args.img_size,
            device=args.device,
            resume=args.resume,
            pretrained=not args.scratch
        )
