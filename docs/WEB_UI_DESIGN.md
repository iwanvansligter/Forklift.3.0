# Web UI Design

## Technology Stack

### Frontend
- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **UI Library**: Material-UI (MUI) or Tailwind CSS + HeadlessUI
- **State Management**: React Query (for server state) + Zustand (for client state)
- **Routing**: React Router v6
- **Video Player**: HLS.js (for HLS streaming) or Video.js
- **WebSocket**: Native WebSocket API with reconnection logic
- **Charts**: Recharts or Chart.js
- **Date Handling**: date-fns

### Streaming Technology Choice

**Selected: HLS (HTTP Live Streaming)**

**Justification:**
| Feature | HLS | WebRTC | MJPEG |
|---------|-----|--------|-------|
| Latency | 2-10s | <1s | 0.5-2s |
| Scalability | Excellent (CDN) | Limited | Poor |
| Browser Support | Universal | Good | Universal |
| Server Complexity | Medium | High | Low |
| Bandwidth Efficiency | Excellent | Good | Poor |
| Multiple Viewers | Excellent | Poor | Medium |

**Decision:** HLS for production system due to:
- Scalability (multiple users can watch same stream)
- No dedicated WebRTC signaling server needed
- Can be cached/CDN-distributed
- Acceptable latency (2-5s) for monitoring use case
- Fallback to MJPEG for MVP/testing

### Overlay Rendering

**Selected: Client-side rendering**

**Justification:**
- **Server-side**: Lower client CPU usage, but higher bandwidth, no interactivity
- **Client-side**: Interactive overlays, lower bandwidth, better UX

**Implementation:**
- Canvas overlay synchronized with video frames
- WebSocket provides detection data with timestamps
- Client matches video timestamp to detection data
- Renders bounding boxes, labels, confidence scores

---

## Page Structure

```
┌─────────────────────────────────────────────────────────────┐
│  Navbar: Logo | Live View | Events | Knowledge | Settings  │
└─────────────────────────────────────────────────────────────┘
│                                                               │
│  [Page Content]                                               │
│                                                               │
└───────────────────────────────────────────────────────────────┘
```

---

## 1. Live View Page

### Layout

```
┌───────────────────────────────────────────────────────────────┐
│ Camera: [Warehouse Entry ▼]     Status: ● Live    FPS: 24.5  │
├───────────────────────────────────┬───────────────────────────┤
│                                   │  ACTIVE DETECTIONS        │
│                                   ├───────────────────────────┤
│                                   │ ┌─────────────────────┐   │
│                                   │ │ FL-001              │   │
│        VIDEO STREAM               │ │ Status: LOADED      │   │
│      (with overlays)              │ │ Confidence: 87%     │   │
│                                   │ │ Track: #15 (8.5s)   │   │
│                                   │ │ [View Details]      │   │
│                                   │ └─────────────────────┘   │
│                                   │ ┌─────────────────────┐   │
│                                   │ │ FL-002              │   │
│                                   │ │ Status: UNLOADED    │   │
│                                   │ │ Confidence: 91%     │   │
│                                   │ │ Track: #16 (12.3s)  │   │
│                                   │ └─────────────────────┘   │
│                                   │                           │
│                                   │  RECENT EVENTS            │
│                                   ├───────────────────────────┤
│                                   │ 14:30:52 FL-001 LOADED    │
│                                   │ 14:29:18 FL-002 UNLOADED  │
│                                   │ 14:27:43 FL-001 UNLOADED  │
└───────────────────────────────────┴───────────────────────────┘
```

### Video Overlay Elements

On the video stream, render:

1. **Bounding Boxes**
   - Color: Green (LOADED) / Blue (UNLOADED) / Yellow (UNKNOWN)
   - Line width: 3px
   - Corner markers for better visibility

2. **Forklift Labels** (above bbox)
   ```
   ┌─────────────────────┐
   │ FL-001 | LOADED | 87% │
   └─────────────────────┘
   ```

3. **Track Trail** (optional)
   - Show last 10 positions as fading dots
   - Helps visualize movement

4. **Zone Overlays** (optional)
   - Semi-transparent polygons showing detection zones
   - Toggle on/off

### Controls

- **Camera Selector**: Dropdown to switch between cameras
- **Playback Controls**: Pause/Resume (pauses processing display, not stream)
- **Overlay Toggle**: Show/hide overlays, zones, track trails
- **Screenshot**: Capture current frame
- **Fullscreen**: Expand video to fullscreen

### Active Detections Panel

Real-time list of forklifts currently in frame:
- Forklift ID (or "UNKNOWN")
- Status (LOADED/UNLOADED)
- Confidence percentage
- Track ID and duration
- "View Details" → Opens event history for this forklift

### Recent Events Panel

Last 10 events from this camera:
- Timestamp
- Forklift ID
- Status
- Click to view event detail

---

## 2. Events Page

### Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  FILTERS                                                         │
│  Camera: [All ▼] Forklift: [All ▼] Status: [All ▼]             │
│  Date Range: [2025-01-01] to [2025-01-12]  [Apply Filters]     │
│  Reviewed: [ ] Only Unreviewed  [ ] Incorrect Only              │
└─────────────────────────────────────────────────────────────────┘
│                                                                  │
│  EVENTS (1,523 results)                            [Export CSV] │
├────────┬─────────┬──────────┬────────┬──────────┬──────────────┤
│ Time   │ Camera  │ Forklift │ Status │ Conf.    │ Actions      │
├────────┼─────────┼──────────┼────────┼──────────┼──────────────┤
│14:30:52│ Cam 1   │ FL-001   │LOADED  │ 87% 🟢   │ View | Label│
│14:29:18│ Cam 1   │ FL-002   │UNLOADED│ 91% 🟢   │ View | Label│
│14:27:43│ Cam 1   │ FL-001   │UNLOADED│ 84% 🟡   │ View | Label│
│  ...   │         │          │        │          │              │
└────────┴─────────┴──────────┴────────┴──────────┴──────────────┘
│                                                                  │
│  [< Previous]  Page 1 of 31  [Next >]                           │
└──────────────────────────────────────────────────────────────────┘
```

### Event Detail Modal

Clicking "View" opens modal:

```
┌──────────────────────────────────────────────────────────────┐
│  Event: evt_20250112_143052_cam1_fl001              [X Close]│
├──────────────────────────────────────────────────────────────┤
│  ┌────────────────────┐  │  DETAILS                          │
│  │                    │  │  Timestamp: 2025-01-12 14:30:52   │
│  │   [SNAPSHOT]       │  │  Camera: Warehouse Entry          │
│  │                    │  │  Forklift ID: FL-001 (conf: 92%)  │
│  │  (with bbox)       │  │  Status: LOADED (conf: 87%)       │
│  │                    │  │  Track: #15 (duration: 8.5s)      │
│  └────────────────────┘  │  Previous State: UNLOADED         │
│                          │                                   │
│  [Full Image] [Crop] [Clip]                                 │
│                          │  CLASSIFICATION                   │
│  REVIEW STATUS           │  Method: Pallet Detector          │
│  ⚪ Not Reviewed         │  Pallet Detected: Yes (89%)       │
│  ⚪ Correct              │                                   │
│  ⚪ Incorrect            │  OCR RESULTS                      │
│  ⚪ Uncertain            │  Raw Text: "FL-001"               │
│                          │  Confidence: 92%                  │
│  If Incorrect:           │                                   │
│  Actual Status: [Select ▼]                                  │
│  ☑ Move to Knowledge    │                                   │
│  Label: [unloaded ▼]    │                                   │
│                          │                                   │
│  Notes: ________________│                                   │
│         ________________│                                   │
│                          │                                   │
│  [Submit Review]         │                                   │
└──────────────────────────────────────────────────────────────┘
```

### Labeling Workflow

1. User marks event as "Incorrect"
2. Selects actual status (LOADED/UNLOADED)
3. Optionally enables "Move to Knowledge"
4. Selects knowledge label
5. Adds notes
6. Submits → Event marked as reviewed, image moved to knowledge base

### Bulk Actions

- Select multiple events (checkboxes)
- Bulk label as correct/incorrect
- Bulk export
- Bulk delete

---

## 3. Knowledge Base Page

### Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  KNOWLEDGE BASE STATS                                            │
│  ┌──────────┬──────────┬──────────┬──────────┐                  │
│  │ Loaded   │ Unloaded │ Unknown  │ Difficult│                  │
│  │  1,823   │  1,456   │   187    │    76    │                  │
│  └──────────┴──────────┴──────────┴──────────┘                  │
│                                                                  │
│  FILTERS  Label: [All ▼] Source: [All ▼] Forklift: [All ▼]     │
│           Reviewed: [ ] Unreviewed Only                          │
│                                                [Upload] [Export] │
├─────────────────────────────────────────────────────────────────┤
│  GALLERY VIEW                                                    │
│  ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐      │
│  │img │ │img │ │img │ │img │ │img │ │img │ │img │ │img │      │
│  │    │ │    │ │    │ │    │ │    │ │    │ │    │ │    │      │
│  │🟢  │ │🔴  │ │🟡  │ │🟢  │ │🟢  │ │🟡  │ │🟢  │ │🔴  │      │
│  │LOAD│ │UNLD│ │UNK │ │LOAD│ │LOAD│ │UNK │ │LOAD│ │UNLD│      │
│  └────┘ └────┘ └────┘ └────┘ └────┘ └────┘ └────┘ └────┘      │
│  (Click image to view details and relabel)                       │
└─────────────────────────────────────────────────────────────────┘
```

### Image Detail Modal

```
┌──────────────────────────────────────────────────────────────┐
│  Image: img_001                                     [X Close] │
├──────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────┐  │  METADATA                │
│  │                             │  │  Filename: FL-001_xxx.jpg│
│  │      [FULL IMAGE]           │  │  Label: loaded           │
│  │                             │  │  Source: auto            │
│  │                             │  │  Confidence: 87%         │
│  └─────────────────────────────┘  │  Forklift: FL-001        │
│                                    │  Captured: 2025-01-12    │
│  RELABEL                           │  Event ID: evt_xxx       │
│  New Label: [Select ▼]            │  Reviewed: No            │
│    ⚪ loaded                       │                          │
│    ⚪ unloaded                     │  ACTIONS                 │
│    ⚪ unknown                      │  [View Original Event]   │
│    ⚪ difficult                    │  [Download Image]        │
│                                    │  [Delete from KB]        │
│  Notes: ___________________        │                          │
│                                    │                          │
│  [Save Changes]                    │                          │
└──────────────────────────────────────────────────────────────┘
```

### Upload Dialog

- Drag-and-drop or file picker
- Select label (loaded/unloaded/unknown/difficult)
- Optionally specify forklift ID
- Add notes
- Upload multiple images at once

### Export Functionality

- Export as ZIP (organized by label)
- Export metadata as CSV
- Filter before export (e.g., only "loaded" images)

---

## 4. Settings Page

### Sections

#### 4.1 Detection Thresholds
```
┌─────────────────────────────────────────┐
│ DETECTION                                │
│ Forklift Confidence: [0.6   ] (0-1)     │
│ Min Bbox Area:       [5000  ] (pixels)  │
│                                          │
│ CLASSIFICATION                           │
│ Loaded Confidence:   [0.7   ]           │
│ Unloaded Confidence: [0.7   ]           │
│ Pallet Detection:    [0.6   ]           │
│ Stabilization Frames:[5     ]           │
│                                          │
│ OCR                                      │
│ Min Confidence:      [0.6   ]           │
│ Stabilization Frames:[10    ]           │
│ ID Pattern Regex:    [^[A-Z]{2,4}-\d{2,4}$] │
│                                          │
│ EVENT CREATION                           │
│ Cooldown (seconds):  [30    ]           │
│ Min Track Duration:  [3.0   ]           │
│ ☑ Require State Transition              │
│                                          │
│ [Save Changes] [Reset to Defaults]      │
└─────────────────────────────────────────┘
```

#### 4.2 Camera Configuration
- Add/edit/remove cameras
- Test RTSP connection
- Configure zones (draw polygons on canvas)

#### 4.3 System Settings
- Data retention period
- Auto-cleanup settings
- Notification preferences
- User management (if multi-user)

#### 4.4 Model Management
- Current model versions
- Upload new models
- A/B testing configuration

---

## 5. Dashboard Page (Optional)

### Summary Cards
```
┌──────────────────────────────────────────────────────────────┐
│  TODAY'S SUMMARY                         2025-01-12          │
│  ┌────────────┬────────────┬────────────┬────────────┐      │
│  │ Events     │ Loaded     │ Unloaded   │ Accuracy   │      │
│  │    145     │     78     │     67     │   95.2%    │      │
│  └────────────┴────────────┴────────────┴────────────┘      │
│                                                              │
│  TIMELINE (Last 24 Hours)                                    │
│  [Line Chart showing events per hour]                        │
│                                                              │
│  FORKLIFT ACTIVITY                                           │
│  [Bar Chart: events per forklift]                            │
│                                                              │
│  CAMERA STATUS                                               │
│  Camera 1: ● Active | 24.5 FPS | 145 events today          │
│  Camera 2: ● Active | 23.8 FPS | 98 events today           │
└──────────────────────────────────────────────────────────────┘
```

---

## Client-Side State Management

### Global State (Zustand)
```typescript
interface AppState {
  selectedCamera: string | null;
  filters: EventFilters;
  theme: 'light' | 'dark';
  user: User | null;
}
```

### Server State (React Query)
```typescript
// Queries
useQuery('cameras', fetchCameras);
useQuery(['events', filters], () => fetchEvents(filters));
useQuery(['event', eventId], () => fetchEvent(eventId));
useQuery('knowledge-stats', fetchKnowledgeStats);

// Mutations
useMutation('labelEvent', labelEvent);
useMutation('uploadKnowledge', uploadKnowledgeImage);
```

### WebSocket State
```typescript
interface DetectionUpdate {
  camera_id: string;
  detections: Detection[];
  timestamp: string;
}

// Hook
const { detections, isConnected } = useWebSocket({
  url: 'ws://localhost:8000/api/ws/live',
  camera_id: selectedCamera
});
```

---

## Video Player Implementation

### Using HLS.js

```typescript
import Hls from 'hls.js';

function VideoPlayer({ streamUrl, overlays }) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const hls = new Hls();
    hls.loadSource(streamUrl);
    hls.attachMedia(videoRef.current);
  }, [streamUrl]);

  // Render overlays on canvas
  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');

    // Clear canvas
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Draw bounding boxes and labels
    overlays.forEach(detection => {
      drawBoundingBox(ctx, detection);
      drawLabel(ctx, detection);
    });
  }, [overlays]);

  return (
    <div style={{ position: 'relative' }}>
      <video ref={videoRef} />
      <canvas
        ref={canvasRef}
        style={{ position: 'absolute', top: 0, left: 0 }}
      />
    </div>
  );
}
```

### Overlay Synchronization

1. WebSocket provides detections with timestamps
2. Video player reports current playback time
3. Match detection timestamp to video time (compensate for HLS delay)
4. Render overlays for current time window

---

## Performance Considerations

### Optimization Strategies

1. **Video Streaming**
   - Use adaptive bitrate (HLS)
   - Serve from CDN if possible
   - Implement video.js with quality selector

2. **Event List**
   - Virtualized scrolling (react-window)
   - Lazy load images (intersection observer)
   - Server-side pagination

3. **Knowledge Gallery**
   - Thumbnail generation on server
   - Infinite scroll with virtual grid
   - Image lazy loading

4. **WebSocket**
   - Automatic reconnection
   - Message batching (accumulate updates, render at 30 FPS)
   - Selective subscriptions (only active camera)

5. **Canvas Rendering**
   - RequestAnimationFrame for smooth updates
   - Avoid unnecessary redraws
   - Offscreen canvas for complex drawings

---

## Responsive Design

- Desktop-first (monitoring station)
- Tablet support (portrait/landscape)
- Mobile: Limited to event viewing and labeling (no live view due to bandwidth)

---

## Accessibility

- ARIA labels for all interactive elements
- Keyboard navigation support
- High contrast mode for overlays
- Screen reader announcements for new events
