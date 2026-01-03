"""
Training Monitor Script

This script monitors the training progress and shows real-time metrics.
"""

import time
from pathlib import Path
import os

def monitor_training():
    """Monitor the training progress by watching the log files."""

    # Path to the training runs
    runs_dir = Path(r"C:\Users\iwanv\OneDrive - HAN\Documenten\Han\Minor\Forklift.2.0\dataset\forklift\runs\forklift\loaded_unloaded_v1")

    print("=" * 70)
    print("TRAINING MONITOR")
    print("=" * 70)
    print(f"\nMonitoring directory: {runs_dir}")

    if not runs_dir.exists():
        print("\nWaiting for training to start...")
        # Wait for the directory to be created
        while not runs_dir.exists():
            time.sleep(2)

    print("\nTraining has started!")
    print("\nPress Ctrl+C to stop monitoring (training will continue in background)")
    print("-" * 70)

    # Monitor the results.csv file
    results_csv = runs_dir / "results.csv"

    last_size = 0
    while True:
        try:
            if results_csv.exists():
                current_size = results_csv.stat().st_size

                if current_size > last_size:
                    # Read the last few lines of the CSV
                    with open(results_csv, 'r') as f:
                        lines = f.readlines()

                    if len(lines) > 1:  # Skip header
                        # Print the last line (most recent epoch)
                        last_line = lines[-1].strip()
                        if last_line:
                            print(f"Progress: {last_line}")

                    last_size = current_size

            # Check if training is complete
            best_pt = runs_dir / "weights" / "best.pt"
            if best_pt.exists():
                print("\n" + "=" * 70)
                print("TRAINING COMPLETED!")
                print("=" * 70)
                print(f"\nBest model saved to: {best_pt}")
                break

            time.sleep(5)  # Check every 5 seconds

        except KeyboardInterrupt:
            print("\n\nMonitoring stopped (training continues in background)")
            print(f"Check progress at: {runs_dir}")
            break
        except Exception as e:
            print(f"\nError: {e}")
            time.sleep(5)

if __name__ == "__main__":
    monitor_training()
