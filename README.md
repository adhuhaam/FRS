# FRS

Face Recognition System MVP scaffold for an edge-first architecture:

- **Railway backend** handles registration, one-time embedding generation, database storage, and sync.
- **Mobile devices** handle camera capture, live embeddings, local matching, SQLite storage, and offline recognition.

See [`docs/architecture.md`](docs/architecture.md) for the system design and embedding compatibility contract, and [`docs/planning.md`](docs/planning.md) for detailed product planning notes.

## Repository layout

```text
backend/  FastAPI API for registration and sync
mobile/   Expo app shell for offline sync and local matching
docs/     Architecture and planning notes
```

## Backend quick start

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Register a person:

```bash
curl -F "name=Ada Lovelace" -F "photo=@face.jpg" http://localhost:8000/people
```

Sync embeddings:

```bash
curl http://localhost:8000/sync?cursor=0
```

## Mobile quick start

```bash
cd mobile
npm install
npm run start
```

The mobile app currently includes the SQLite sync and cosine-matching path. Add a TensorFlow Lite/Core ML ArcFace-compatible model in `mobile/src/recognition/liveEmbedding.ts` before using real camera recognition.
