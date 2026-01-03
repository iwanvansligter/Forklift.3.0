# Implementation Roadmap

## Overview

This document provides a step-by-step implementation plan for the Forklift Detection System, from MVP to production-ready deployment.

---

## Phase 1: MVP (Minimum Viable Product)
**Timeline**: 2-3 weeks
**Goal**: Functional system with basic detection, classification, and web interface

### Week 1: Core Infrastructure

#### Days 1-2: Environment Setup
- [ ] Set up Python virtual environment
- [ ] Install dependencies (PyTorch, OpenCV, FastAPI, etc.)
- [ ] Configure database (PostgreSQL or SQLite for MVP)
- [ ] Initialize project structure
- [ ] Set up Git repository and version control

**Deliverables:**
- `requirements.txt` with all dependencies
- Database schema initialized
- Basic configuration files loaded

#### Days 3-4: Stream Ingest & Basic Detection
- [ ] Implement RTSP stream ingestion using OpenCV
- [ ] Set up frame buffer and FPS control
- [ ] Download pretrained YOLOv8 model
- [ ] Test detection on sample videos
- [ ] Implement basic tracking (SORT or ByteTrack)

**Deliverables:**
- `app/backend/services/stream_ingest.py` functional
- `app/backend/services/detection.py` working with pretrained model
- Detections logged to console

#### Days 5-7: Classification & OCR (MVP Approach)
- [ ] Implement rule-based load classification
  - Extract fork region
  - Analyze pixel variance and edge density
  - Classify as LOADED/UNLOADED
- [ ] Set up EasyOCR for forklift ID recognition
- [ ] Test OCR with sample images
- [ ] Implement ID pattern validation

**Deliverables:**
- `app/backend/services/classification.py` with rule-based classifier
- `app/backend/services/ocr.py` with EasyOCR integration
- 60-70% accuracy on test videos (acceptable for MVP)

### Week 2: Event Logic & Backend API

#### Days 8-9: Event Engine
- [ ] Implement track state management
- [ ] Create event deduplication logic
- [ ] Implement event creation and storage
- [ ] Save snapshots and metadata to disk
- [ ] Store events in database

**Deliverables:**
- `app/backend/services/event_engine.py` functional
- Events stored in `data/events/` with proper structure
- Database populated with event records

#### Days 10-11: Backend API
- [ ] Set up FastAPI application
- [ ] Implement core API endpoints:
  - `GET /api/cameras`
  - `GET /api/events` (with pagination and filtering)
  - `GET /api/events/{event_id}`
  - `GET /api/events/{event_id}/snapshot`
  - `POST /api/events/{event_id}/label`
- [ ] Add CORS middleware for frontend
- [ ] Implement basic error handling

**Deliverables:**
- `app/backend/api/main.py` with FastAPI app
- All core API endpoints functional
- API documentation (automatic via FastAPI)

#### Days 12-14: Video Streaming
- [ ] Implement MJPEG streaming (simpler than HLS for MVP)
- [ ] Add endpoint: `GET /api/stream/{camera_id}/mjpeg`
- [ ] Test streaming with multiple clients
- [ ] Add WebSocket for real-time detection updates (optional for MVP)

**Deliverables:**
- Live video streaming functional
- 2-5 FPS acceptable for MVP

### Week 3: Frontend & Integration

#### Days 15-17: Frontend Development
- [ ] Initialize React + TypeScript project (Vite)
- [ ] Create basic layout (Navbar, routing)
- [ ] **Live View Page:**
  - Video player (MJPEG stream)
  - Basic overlay rendering (bounding boxes)
  - Active detections panel
- [ ] **Events Page:**
  - Event list with filters
  - Event detail modal
  - Labeling interface
- [ ] **Settings Page:**
  - Threshold configuration UI

**Deliverables:**
- Functional web UI with 3 main pages
- Basic styling (can be minimal for MVP)

#### Days 18-19: Integration & Testing
- [ ] Connect frontend to backend API
- [ ] Test end-to-end workflow:
  1. Stream ingestion
  2. Detection and tracking
  3. Event creation
  4. Display in web UI
  5. Event labeling
- [ ] Fix bugs and edge cases
- [ ] Performance testing (single camera)

**Deliverables:**
- Fully integrated system
- End-to-end functionality verified

#### Days 20-21: Documentation & Deployment Prep
- [ ] Write deployment guide
- [ ] Create Docker Compose configuration
- [ ] Set up logging and monitoring
- [ ] User acceptance testing
- [ ] Bug fixes

**Deliverables:**
- `docker-compose.yml` for easy deployment
- Deployment documentation
- System ready for pilot deployment

---

## Phase 2: Production-Ready System
**Timeline**: 4-6 weeks
**Goal**: Improved accuracy, scalability, and robustness

### Weeks 4-5: Model Training & Improvement

#### Custom Forklift Detector Training
- [ ] Collect and annotate 5,000+ forklift images
  - Use LabelImg or CVAT
  - Include varied conditions (angles, lighting, models)
- [ ] Train YOLOv8-medium on custom dataset
- [ ] Evaluate model (mAP, precision, recall)
- [ ] Export to ONNX for deployment
- [ ] A/B test against pretrained model

**Target Metrics:**
- mAP@0.5: ≥ 0.90
- Inference time: < 50ms per frame (GPU)

#### Load Classification Training
- [ ] Collect labeled dataset:
  - Extract fork regions from events
  - Manual labeling: loaded/unloaded
  - Aim for 2,000+ images (balanced)
- [ ] Train pallet detector (YOLOv8-nano)
- [ ] Train binary classifier (ResNet18)
- [ ] Implement hybrid approach
- [ ] Evaluate on test set

**Target Metrics:**
- Accuracy: ≥ 85%
- False positive rate: < 10%

#### OCR Improvement
- [ ] Analyze OCR failure cases
- [ ] Implement ROI-based strategy
- [ ] Fine-tune preprocessing pipeline
- [ ] Add forklift registry for validation

**Target Metrics:**
- ID recognition accuracy: ≥ 90%
- UNKNOWN rate: < 5%

### Week 6: Scalability & Performance

#### Multi-Camera Support
- [ ] Refactor stream ingest for multiple cameras
- [ ] Implement parallel processing (multiprocessing)
- [ ] Add camera health monitoring
- [ ] Load balancing for inference workers

**Target:**
- Support 4+ cameras simultaneously
- Maintain 10+ FPS per camera

#### HLS Streaming
- [ ] Replace MJPEG with HLS for scalability
- [ ] Set up FFmpeg-based HLS generation
- [ ] Serve HLS segments via API
- [ ] Update frontend to use HLS.js

**Benefits:**
- Lower bandwidth usage
- Better scalability (CDN-ready)
- Adaptive bitrate

#### Database Optimization
- [ ] Add indexes for common queries
- [ ] Implement connection pooling
- [ ] Set up database backups
- [ ] Optimize event queries (pagination, filtering)

#### Caching & Performance
- [ ] Add Redis for caching (camera status, recent events)
- [ ] Implement API response caching
- [ ] Optimize image serving (thumbnails)

### Week 7: Advanced Features

#### Knowledge Base & Active Learning
- [ ] Implement automatic knowledge base population
- [ ] High-confidence events → auto-labeled
- [ ] Low-confidence events → manual review queue
- [ ] Periodic model retraining pipeline

**Workflow:**
```
Event Created
    ↓
Confidence > 0.9 → Add to Knowledge (auto-labeled)
    ↓
Confidence < 0.7 → Flag for Review
    ↓
User Reviews → Corrects Label
    ↓
Add to Knowledge (reviewed)
    ↓
Weekly Retrain Models
```

#### Zone-Based Detection
- [ ] Implement zone polygon drawing tool (frontend)
- [ ] Add zone configuration management
- [ ] Implement point-in-polygon checking
- [ ] Zone-based event filtering

#### Analytics Dashboard
- [ ] Implement analytics endpoints
- [ ] Build dashboard page:
  - Events timeline (hourly/daily)
  - Forklift activity charts
  - Camera status overview
  - Accuracy metrics
- [ ] Export reports (PDF/CSV)

### Week 8: Monitoring, Security & Deployment

#### Monitoring & Alerting
- [ ] Integrate Prometheus for metrics
- [ ] Set up Grafana dashboards
- [ ] Implement health checks
- [ ] Add error alerting (Slack/email)

**Metrics to Monitor:**
- Inference FPS per camera
- Event creation rate
- API latency
- Database performance
- Disk usage

#### Security Hardening
- [ ] Implement API key authentication
- [ ] Add HTTPS support
- [ ] Rate limiting
- [ ] Input validation and sanitization
- [ ] Security audit

#### Production Deployment
- [ ] Kubernetes manifests (optional, for scaling)
- [ ] CI/CD pipeline (GitHub Actions)
- [ ] Staging environment setup
- [ ] Production deployment
- [ ] Load testing

**Deployment Checklist:**
- [ ] Environment variables configured
- [ ] Database backed up
- [ ] Logs centralized
- [ ] Monitoring active
- [ ] Documentation complete

---

## Phase 3: Scaling & Enhancement
**Timeline**: Ongoing
**Goal**: Support 20+ cameras, advanced features, continuous improvement

### Months 3-6: Scaling

#### Infrastructure Scaling
- [ ] Deploy on Kubernetes cluster
- [ ] Horizontal scaling of inference workers
- [ ] Multi-region deployment (if needed)
- [ ] CDN for video streaming

#### Advanced ML Features
- [ ] Multi-object tracking improvements
- [ ] Forklift ReID for cross-camera tracking
- [ ] Anomaly detection (unusual behavior)
- [ ] Predictive maintenance (track forklift usage)

#### Integration & Automation
- [ ] ERP system integration (track loads to orders)
- [ ] Automated reporting to stakeholders
- [ ] Mobile app (iOS/Android) for monitoring
- [ ] Voice alerts (Alexa/Google Home integration)

### Continuous Improvement

#### Model Retraining Pipeline
```
Weekly:
- [ ] Aggregate new labeled images from knowledge base
- [ ] Retrain models if sufficient new data (1,000+ images)
- [ ] A/B test new model version
- [ ] Deploy if performance improved

Monthly:
- [ ] Review false positives/negatives
- [ ] Update classification logic
- [ ] Tune thresholds based on metrics
```

#### User Feedback Loop
- [ ] Collect user feedback on events
- [ ] Analyze mislabeled events
- [ ] Identify difficult scenarios
- [ ] Add to training dataset

---

## Dependencies & Prerequisites

### Hardware Requirements

**MVP:**
- CPU: 8+ cores
- RAM: 16GB
- GPU: NVIDIA GPU with 4GB+ VRAM (e.g., GTX 1650 or better)
- Storage: 500GB SSD

**Production:**
- CPU: 16+ cores
- RAM: 32GB
- GPU: NVIDIA GPU with 8GB+ VRAM (e.g., RTX 3070 or better)
- Storage: 2TB SSD
- Network: 1 Gbps+ for multiple RTSP streams

### Software Requirements

**Backend:**
```
Python 3.10+
PyTorch 2.0+
OpenCV 4.8+
FastAPI 0.104+
PostgreSQL 14+
Redis 7.0+
FFmpeg 6.0+
```

**Frontend:**
```
Node.js 18+
React 18+
TypeScript 5+
Vite 5+
```

**Infrastructure:**
```
Docker 24+
Docker Compose 2.20+
Kubernetes 1.28+ (optional)
Nginx 1.24+
```

### Training Data Requirements

| Component | Minimum Images | Recommended | Labeling Tool |
|-----------|----------------|-------------|---------------|
| Forklift Detector | 2,000 | 5,000+ | LabelImg, CVAT |
| Load Classifier | 1,000 | 2,000+ | Manual labeling |
| Pallet Detector | 1,000 | 2,000+ | LabelImg |
| OCR Fine-tuning | 500 | 1,000+ | Manual annotation |

---

## Risk Mitigation

### Technical Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| OCR fails in low light | High | Add IR illuminators, train on low-light data |
| Forklift ID not visible | High | Fallback to track-based identification |
| Multiple forklifts occlude each other | Medium | Use ReID tracker, accept occasional errors |
| Classification flickers | Medium | Increase stabilization buffer, tune thresholds |
| RTSP stream drops | High | Automatic reconnection, alerts |
| GPU memory overflow | Medium | Batch size tuning, FP16 inference |

### Operational Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| False positives annoy users | High | Active learning, user feedback loop |
| System overload with 10+ cameras | High | Horizontal scaling, load balancing |
| Storage fills up quickly | Medium | Automatic cleanup, compression |
| Users don't label events | Medium | Gamification, incentives |

---

## Success Metrics

### MVP Success Criteria
- ✅ System detects forklifts in real-time (5+ FPS)
- ✅ Load classification accuracy ≥ 60%
- ✅ Events created and stored correctly
- ✅ Web UI displays live feed and events
- ✅ Users can label events

### Production Success Criteria
- ✅ Detection accuracy ≥ 95% (mAP)
- ✅ Load classification accuracy ≥ 85%
- ✅ Forklift ID recognition ≥ 90%
- ✅ System handles 5+ cameras at 10 FPS each
- ✅ Event deduplication works correctly (< 2% duplicate rate)
- ✅ Web UI responsive and stable
- ✅ Uptime ≥ 99.5%

### Business Impact Metrics
- Reduction in manual load tracking time
- Improved inventory accuracy
- Faster issue identification
- Better forklift utilization tracking

---

## Post-Deployment Checklist

- [ ] Monitor system performance for first week
- [ ] Collect user feedback
- [ ] Tune thresholds based on real-world data
- [ ] Review false positives/negatives
- [ ] Update documentation with lessons learned
- [ ] Plan next iteration

---

## Quick Start Commands

### MVP Deployment

```bash
# 1. Clone and setup
git clone <repo_url>
cd forklift.2.0
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows
pip install -r requirements.txt

# 2. Initialize database
python scripts/database_init.py

# 3. Download pretrained models (MVP)
python scripts/download_models.py

# 4. Configure cameras
nano configs/cameras.yaml  # Edit RTSP URLs

# 5. Start backend
cd app/backend
uvicorn api.main:app --host 0.0.0.0 --port 8000

# 6. Start inference worker (separate terminal)
python workers/inference_worker.py

# 7. Start frontend (separate terminal)
cd app/frontend
npm install
npm run dev

# 8. Access web UI
# http://localhost:5173
```

### Production Deployment (Docker)

```bash
# 1. Configure environment
cp .env.example .env
nano .env  # Edit configuration

# 2. Build and start services
docker-compose up -d

# 3. Initialize database
docker-compose exec backend python scripts/database_init.py

# 4. Check status
docker-compose ps
docker-compose logs -f

# 5. Access web UI
# http://localhost:80
```

---

## Support & Maintenance

### Daily Tasks
- Monitor system health
- Review flagged events
- Check storage usage

### Weekly Tasks
- Review accuracy metrics
- Label uncertain events
- Backup database

### Monthly Tasks
- Retrain models with new data
- Analyze trends and patterns
- Update documentation
- Security patches

---

## Conclusion

This roadmap provides a structured approach to building a production-grade forklift detection system. Start with the MVP to validate the concept, then iteratively improve accuracy, scalability, and features.

**Key Success Factors:**
1. **Start Simple**: MVP with rule-based classification
2. **Iterate Fast**: Deploy early, collect data, improve
3. **User Feedback**: Active learning loop is critical
4. **Monitor Everything**: Metrics drive improvement
5. **Scale Gradually**: Don't over-engineer early

Good luck! 🚀
