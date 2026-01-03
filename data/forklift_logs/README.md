# Forklift Detection Event Logs

This directory contains the event logs for forklift detections with timestamps and load status information.

## Data Storage Format

### Main Log File: `forklift_events.json`

This JSON file stores all forklift detection events with the following structure:

```json
[
  {
    "event_id": "evt_a1b2c3d4",
    "timestamp": "2025-12-17T10:30:45.123456",
    "forklift_id": "FL-001",
    "status": "LOADED",
    "confidence": 0.87,
    "source": "camera",
    "video_file": "video_12345_example.mp4"
  }
]
```

### Field Descriptions

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `event_id` | string | Unique identifier for the event | `evt_a1b2c3d4` |
| `timestamp` | string (ISO 8601) | Date and time when the event occurred | `2025-12-17T10:30:45.123456` |
| `forklift_id` | string | Identifier for the specific forklift | `FL-001`, `FL-ABC` |
| `status` | string | Load status of the forklift | `LOADED` or `UNLOADED` |
| `confidence` | float | Detection confidence score (0.0 to 1.0) | `0.87` |
| `source` | string (optional) | Source of detection | `camera`, `video_upload` |
| `video_file` | string (optional) | Name of the video file if from upload | `video_12345_example.mp4` |

## Status Values

- **LOADED**: Forklift is carrying cargo/pallets
- **UNLOADED**: Forklift is empty (no cargo)

## Timestamp Format

All timestamps are stored in ISO 8601 format with timezone information:
- Format: `YYYY-MM-DDTHH:MM:SS.ffffff`
- Example: `2025-12-17T10:30:45.123456`

This allows for:
- Easy sorting by time
- Timezone conversion when needed
- Precise millisecond tracking

## Data Access

### Via API

**Get all events:**
```bash
GET http://localhost:8000/api/events
```

**Create new event:**
```bash
POST http://localhost:8000/api/events
Content-Type: application/json

{
  "forklift_id": "FL-003",
  "status": "LOADED",
  "confidence": 0.92
}
```

### Via File System

The JSON file can be directly accessed for:
- Backup and archiving
- Data analysis and reporting
- Integration with other systems
- Manual inspection

## File Location

- **Production**: `data/forklift_logs/forklift_events.json`
- **Backups**: Create timestamped copies periodically

## Data Retention

- Events are stored indefinitely by default
- Consider implementing automatic archiving for old events (> 90 days)
- Backup the JSON file regularly

## Example Queries

### Count events by status
```python
import json

with open('forklift_events.json') as f:
    events = json.load(f)

loaded = sum(1 for e in events if e['status'] == 'LOADED')
unloaded = sum(1 for e in events if e['status'] == 'UNLOADED')

print(f"Loaded: {loaded}, Unloaded: {unloaded}")
```

### Get events from today
```python
from datetime import datetime, date

with open('forklift_events.json') as f:
    events = json.load(f)

today = date.today().isoformat()
today_events = [e for e in events if e['timestamp'].startswith(today)]

print(f"Events today: {len(today_events)}")
```

### Filter by forklift ID
```python
import json

with open('forklift_events.json') as f:
    events = json.load(f)

forklift_id = "FL-001"
forklift_events = [e for e in events if e['forklift_id'] == forklift_id]

print(f"Events for {forklift_id}: {len(forklift_events)}")
```

## Data Export

The data can be easily exported to other formats:

### CSV Export
```python
import json
import csv

with open('forklift_events.json') as f:
    events = json.load(f)

with open('forklift_events.csv', 'w', newline='') as f:
    if events:
        writer = csv.DictWriter(f, fieldnames=events[0].keys())
        writer.writeheader()
        writer.writerows(events)
```

### Excel Export
```python
import json
import pandas as pd

with open('forklift_events.json') as f:
    events = json.load(f)

df = pd.DataFrame(events)
df.to_excel('forklift_events.xlsx', index=False)
```

## Backup Strategy

Recommended backup approach:

1. **Daily**: Copy `forklift_events.json` to `backups/forklift_events_YYYYMMDD.json`
2. **Weekly**: Create compressed archive of all logs
3. **Monthly**: Archive to long-term storage

Example backup script:
```bash
# Daily backup
cp forklift_events.json backups/forklift_events_$(date +%Y%m%d).json

# Weekly archive
tar -czf backups/weekly_$(date +%Y%m%d).tar.gz forklift_events.json
```

## Notes

- The file is automatically created when the first event is logged
- Events are stored in reverse chronological order (newest first)
- The API automatically handles file reading and writing
- File size will grow over time - consider implementing rotation/archiving
