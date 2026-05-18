# Facial Recognition System Planning Notes

## Project vision

Build a facial recognition ecosystem with four cooperating parts:

1. Centralized registration system
2. Mobile recognition app
3. Offline on-device recognition
4. Cloud-based sync infrastructure

The system should recognize registered individuals instantly, continue working offline during recognition, allow centralized management of people, and support future scaling.

## System philosophy

### Recognition happens on device

Mobile phones perform:

- face detection
- embedding generation
- face matching
- result display

This keeps recognition fast, offline-capable, low-latency, and inexpensive because the server does not run realtime recognition for every camera frame.

### Registration happens centrally

The server handles:

- person registration
- bulk onboarding
- embedding generation
- user management
- synchronization

This gives administrators centralized control while keeping mobile devices focused on local inference.

## Core components

### Registration backend

Recommended stack:

- FastAPI
- PostgreSQL
- Railway
- DeepFace for the MVP
- InsightFace or ArcFace for a later production-grade embedding pipeline

Responsibilities:

- upload face photos
- detect faces
- generate embeddings
- manage people
- provide sync APIs
- track device sync state

### Admin web application

Recommended stack:

- Next.js
- Vercel

Planned features:

- add, edit, and delete people
- upload individual photos
- bulk import folders, ZIP files, employee exports, or passport photos
- inspect sync versions
- monitor devices and last sync state

The current repository does not scaffold the admin web app yet because the immediate MVP target is one-person offline recognition.

### Mobile recognition application

Recommended stack:

- Expo
- Expo Camera
- TensorFlow Lite, Core ML, or ONNX Runtime for on-device inference
- SQLite for local embeddings and sync cursor storage

Responsibilities:

- camera access
- face scanning
- live embedding generation
- local matching
- result display
- startup and manual sync

## Facial recognition model

Facial recognition should not compare raw images directly.

```text
Face image
    |
AI model
    |
Embedding vector
    |
Mathematical comparison
```

An embedding is a numerical representation of a face, such as:

```json
[0.12, -0.88, 0.33]
```

Typical dimensions are 128, 256, or 512 depending on the model. This scaffold assumes 512-dimensional ArcFace-compatible embeddings.

## Critical compatibility rule

The same embedding model family must be used everywhere.

Example:

- backend uses ArcFace
- mobile must also use ArcFace-compatible mobile inference

If the backend generates embeddings with one model family and mobile generates live embeddings with another, matching will fail even if the cosine-similarity code is correct.

## Registration workflow

1. Admin uploads one or more person images.
2. Backend detects a face.
3. Backend generates an embedding.
4. Backend stores metadata and embedding:

   ```json
   {
     "id": "EMP001",
     "name": "Ahmed",
     "embedding": [0.12, -0.88, 0.33]
   }
   ```

5. Mobile devices sync the latest metadata and embeddings.

## Mobile recognition workflow

1. Camera detects a face.
2. Device generates a live embedding locally.
3. Device compares the live embedding against local SQLite embeddings.
4. Device selects the best match above threshold.
5. Device displays name, employee ID, and confidence score.

## Sync architecture

Recognition is offline, so devices need local copies of:

- embeddings
- user metadata
- sync cursor

`GET /sync` returns:

- new people
- updated people
- deleted people
- next cursor

Important optimization: do not sync raw photos. Sync only embeddings and metadata. This makes sync faster, reduces storage, and improves privacy.

The current scaffold also records `device_id`, last cursor, last synced server version, and last seen time so a future admin dashboard can monitor device sync health.

## MVP scope

The immediate MVP goal is:

> Recognize one registered person offline.

This validates:

- registration
- embedding generation
- sync
- local storage
- local matching
- mobile inference compatibility

### Phase 1: basic registration

- upload person
- generate embedding
- save to database

### Phase 2: mobile detection

- open camera
- detect face

### Phase 3: local recognition

- generate live embedding on device
- match one locally stored person

### Phase 4: sync system

- download embeddings from backend
- process deletes
- store cursor locally
- record device sync state

### Phase 5: production improvements

- multi-face recognition
- liveness detection
- tracking
- analytics
- admin dashboard
- encrypted local database

## Performance notes

- 100 to 1,000 faces: simple local linear cosine search is acceptable.
- 10,000+ faces: optimize local storage, batching, and candidate filtering.
- 100,000+ faces: add vector indexing or hierarchical search.

Future technologies to evaluate:

- FAISS
- pgvector
- Qdrant
- ONNX Runtime

These are not needed for the first one-person offline MVP.

## Security and privacy

Important practices:

- secure API access before production
- avoid storing unnecessary raw images
- obtain consent from registered people
- secure and encrypt embeddings
- encrypt the local mobile database
- avoid logging embedding payloads
- add liveness detection before access-control use cases

Future anti-spoofing measures:

- blink detection
- depth estimation
- screen attack detection
- printed photo attack detection

## Long-term product directions

This architecture can evolve into:

- HR attendance system
- access control system
- smart visitor management
- event check-in platform
- security platform
- smart office ecosystem
