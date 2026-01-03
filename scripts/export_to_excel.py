#!/usr/bin/env python3
"""
Export Forklift Detection Events to Excel

This script exports all forklift detection events from the JSON log
to a formatted Excel spreadsheet with color-coded status and statistics.

Usage:
    python scripts/export_to_excel.py
    python scripts/export_to_excel.py --output custom_name.xlsx
"""

import json
import sys
import argparse
from pathlib import Path
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Paths
BASE_DIR = Path(__file__).parent.parent
LOGS_DIR = BASE_DIR / "data" / "forklift_logs"
LOG_FILE = LOGS_DIR / "forklift_events.json"


def load_events():
    """Load events from JSON file"""
    if not LOG_FILE.exists():
        print(f"❌ No events file found at: {LOG_FILE}")
        print("   Make sure the system has recorded some events first.")
        sys.exit(1)

    with open(LOG_FILE, "r") as f:
        return json.load(f)


def create_excel_export(events, output_path):
    """Create formatted Excel export"""

    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Forklift Events"

    # Define headers
    headers = [
        "Event ID",
        "Timestamp",
        "Date",
        "Time",
        "Forklift ID",
        "Status",
        "Confidence (%)",
        "Source",
        "Video File"
    ]

    # Header styling
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)
    header_alignment = Alignment(horizontal="center", vertical="center")
    border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    # Write headers
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment
        cell.border = border

    # Write data rows
    for row_num, event in enumerate(events, 2):
        try:
            timestamp = datetime.fromisoformat(event["timestamp"].replace('Z', '+00:00'))
        except:
            timestamp = datetime.now()

        # Write data
        ws.cell(row=row_num, column=1, value=event.get("event_id", "")).border = border
        ws.cell(row=row_num, column=2, value=event.get("timestamp", "")).border = border
        ws.cell(row=row_num, column=3, value=timestamp.strftime("%Y-%m-%d")).border = border
        ws.cell(row=row_num, column=4, value=timestamp.strftime("%H:%M:%S")).border = border
        ws.cell(row=row_num, column=5, value=event.get("forklift_id", "")).border = border

        # Status cell with color coding
        status = event.get("status", "UNKNOWN")
        status_cell = ws.cell(row=row_num, column=6, value=status)
        status_cell.border = border
        status_cell.alignment = Alignment(horizontal="center")

        if status == "LOADED":
            status_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            status_cell.font = Font(color="9C0006", bold=True)
        elif status == "UNLOADED":
            status_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            status_cell.font = Font(color="006100", bold=True)

        # Confidence
        confidence = event.get("confidence", 0)
        conf_cell = ws.cell(row=row_num, column=7, value=round(confidence * 100, 1))
        conf_cell.border = border
        conf_cell.alignment = Alignment(horizontal="center")

        # Source and video file
        ws.cell(row=row_num, column=8, value=event.get("source", "camera")).border = border
        ws.cell(row=row_num, column=9, value=event.get("video_file", "")).border = border

    # Auto-adjust column widths
    for col_num in range(1, len(headers) + 1):
        column = get_column_letter(col_num)
        max_length = 0
        for cell in ws[column]:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
        ws.column_dimensions[column].width = max_length + 3

    # Add summary section
    summary_row = len(events) + 3

    # Summary title
    summary_title = ws.cell(row=summary_row, column=1, value="📊 SUMMARY STATISTICS")
    summary_title.font = Font(bold=True, size=14, color="4472C4")

    # Calculate statistics
    loaded_count = sum(1 for e in events if e.get("status") == "LOADED")
    unloaded_count = sum(1 for e in events if e.get("status") == "UNLOADED")
    avg_confidence = sum(e.get("confidence", 0) for e in events) / len(events) if events else 0

    # Summary data
    summary_data = [
        ("Total Events:", len(events)),
        ("Loaded:", loaded_count),
        ("Unloaded:", unloaded_count),
        ("Average Confidence:", f"{avg_confidence * 100:.1f}%"),
    ]

    for i, (label, value) in enumerate(summary_data, summary_row + 2):
        label_cell = ws.cell(row=i, column=1, value=label)
        label_cell.font = Font(bold=True)

        value_cell = ws.cell(row=i, column=2, value=value)
        value_cell.font = Font(size=11)

        # Color code the values
        if label == "Loaded:":
            value_cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            value_cell.font = Font(color="9C0006", bold=True)
        elif label == "Unloaded:":
            value_cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            value_cell.font = Font(color="006100", bold=True)

    # Add metadata
    meta_row = summary_row + 8
    ws.cell(row=meta_row, column=1, value=f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}").font = Font(italic=True, color="666666")
    ws.cell(row=meta_row + 1, column=1, value="Forklift Detection System v2.0").font = Font(italic=True, color="666666")

    # Freeze header row
    ws.freeze_panes = "A2"

    # Save file
    wb.save(output_path)
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Export forklift events to Excel")
    parser.add_argument(
        "--output", "-o",
        help="Output file path (default: forklift_events_YYYYMMDD_HHMMSS.xlsx)",
        default=None
    )
    args = parser.parse_args()

    print("=" * 60)
    print("Forklift Detection Events - Excel Export")
    print("=" * 60)
    print()

    # Load events
    print(f"📂 Loading events from: {LOG_FILE}")
    events = load_events()
    print(f"✅ Loaded {len(events)} events")
    print()

    # Calculate stats
    loaded = sum(1 for e in events if e.get("status") == "LOADED")
    unloaded = sum(1 for e in events if e.get("status") == "UNLOADED")

    print(f"Statistics:")
    print(f"  • Total Events: {len(events)}")
    print(f"  • Loaded: {loaded}")
    print(f"  • Unloaded: {unloaded}")
    print()

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = LOGS_DIR / f"forklift_events_{timestamp}.xlsx"

    # Create export
    print(f"📊 Creating Excel export...")
    create_excel_export(events, output_path)

    print(f"✅ Excel file created: {output_path}")
    print(f"   File size: {output_path.stat().st_size / 1024:.1f} KB")
    print()
    print("✨ Export complete!")
    print()
    print("The Excel file includes:")
    print("  • Color-coded status (Red=LOADED, Green=UNLOADED)")
    print("  • Formatted timestamps (Date and Time columns)")
    print("  • Summary statistics")
    print("  • Auto-sized columns")
    print()


if __name__ == "__main__":
    main()
