# FRS Backend

FastAPI service for Railway-hosted registration, embedding generation, storage, and sync.

## Run locally

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

The default embedding provider is deterministic so tests and local development do not need GPU or ML model downloads. For a real Railway deployment, install `requirements-deepface.txt` and set:

```bash
FRS_EMBEDDING_PROVIDER=deepface
FRS_EMBEDDING_MODEL=ArcFace
```

## API

- `POST /people` multipart form with `name`, optional `external_id`, optional JSON `metadata`, and `photo`.
- `GET /sync?cursor=0&device_id=<id>` returns changed people, embeddings, deleted IDs, and the next cursor while recording device sync state.
- `GET /devices` lists mobile devices that have synced, including their last cursor and server version.
- `DELETE /people/{person_id}` soft-deletes a person so devices can remove local records.
- `GET /health` returns service status and the active embedding model.
