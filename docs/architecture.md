# Edge Face Recognition Architecture

This MVP uses Railway only for registration, embedding generation, storage, and sync. Mobile devices perform camera capture, on-device embedding generation, local vector matching, and UI display.

```text
Admin Web App
      |
Registration Backend on Railway
      |
Embeddings Database
      |
Sync API
      |
Mobile Devices
      |
Offline Recognition
```

## Responsibilities

### Railway backend

- Accept registration photos with `POST /people`.
- Generate a face embedding once per registered person.
- Store names, IDs, metadata, soft-delete state, embeddings, and device sync state in PostgreSQL.
- Expose `GET /sync?cursor=<version>` so phones can download only changed records.
- Expose `GET /devices` so the future admin dashboard can monitor device sync health.

### Mobile device

- Pull `/sync` on startup and store embeddings in SQLite.
- Generate live embeddings on device with a mobile model.
- Compare live embeddings against local SQLite embeddings with cosine similarity.
- Continue recognizing people when the network or Railway is unavailable.

## Critical model contract

Registration embeddings and live mobile embeddings must be produced by compatible models.

The scaffold defaults to:

- Model family: `ArcFace`
- Embedding dimension: `512`
- Similarity: cosine similarity over L2-normalized vectors

For production, the backend should run DeepFace/InsightFace with `ArcFace`, and the mobile app should bundle a TensorFlow Lite/Core ML ArcFace-compatible model. Do not mix FaceNet, MobileFaceNet, ArcFace, and proprietary embeddings in the same local matching database unless you namespace and filter by `embedding_model`.

## Sync protocol

1. Device reads its local cursor from SQLite.
2. Device loads or creates a persistent local device ID.
3. Device calls `GET /sync?cursor=<local_cursor>&device_id=<device_id>`.
4. Backend records the device's last cursor, last synced server version, and last seen time.
5. Backend returns:
   - `people`: active people changed after the cursor, including embeddings.
   - `deleted_person_ids`: records deleted after the cursor.
   - `next_cursor`: latest server version.
6. Device upserts people, deletes removed IDs, then stores `next_cursor`.

The backend uses soft deletes so devices can remove stale local records during incremental sync.
Raw photos are not included in sync responses; devices receive only metadata and embeddings.

## MVP validation path

1. Run the backend locally with deterministic embeddings.
2. Register one person with `POST /people`.
3. Start the Expo app and sync.
4. Use the offline matcher smoke test to confirm that the local vector search path works.
5. Replace the deterministic backend provider and mobile placeholder with compatible ArcFace implementations.
