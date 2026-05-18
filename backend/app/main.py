import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .database import get_db, init_db
from .embedding import EmbeddingUnavailableError, generate_embedding
from .models import DeviceSyncState, Person, SyncCounter
from .schemas import DeviceResponse, PersonResponse, RegisteredPersonResponse, SyncPerson, SyncResponse


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _next_sync_version(db: Session) -> int:
    counter = db.get(SyncCounter, 1)
    if counter is None:
        counter = SyncCounter(id=1, current_version=0)
        db.add(counter)
        db.flush()

    counter.current_version += 1
    db.flush()
    return counter.current_version


def _server_version(db: Session) -> int:
    counter = db.get(SyncCounter, 1)
    return counter.current_version if counter else 0


def _parse_metadata(raw_metadata: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw_metadata)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="metadata must be valid JSON") from exc

    if not isinstance(parsed, dict):
        raise HTTPException(status_code=400, detail="metadata must be a JSON object")
    return parsed


def _person_response(person: Person) -> PersonResponse:
    return PersonResponse(
        id=person.id,
        external_id=person.external_id,
        name=person.name,
        metadata=person.metadata_json,
        embedding_model=person.embedding_model,
        embedding_provider=person.embedding_provider,
        embedding_dimension=person.embedding_dimension,
        sync_version=person.sync_version,
        updated_at=person.updated_at,
        deleted=person.deleted_at is not None,
    )


def _sync_person(person: Person) -> SyncPerson:
    return SyncPerson(
        id=person.id,
        external_id=person.external_id,
        name=person.name,
        metadata=person.metadata_json,
        embedding=person.embedding_json,
        embedding_model=person.embedding_model,
        embedding_provider=person.embedding_provider,
        embedding_dimension=person.embedding_dimension,
        sync_version=person.sync_version,
        updated_at=person.updated_at,
    )


def _record_device_sync(
    db: Session,
    device_id: str,
    device_name: str | None,
    cursor: int,
    server_version: int,
) -> DeviceSyncState:
    device = db.get(DeviceSyncState, device_id)
    if device is None:
        device = DeviceSyncState(id=device_id)
        db.add(device)

    device.name = device_name or device.name
    device.last_cursor = cursor
    device.last_synced_version = server_version
    device.last_seen_at = datetime.now(timezone.utc)
    db.flush()
    return device


def _device_response(device: DeviceSyncState) -> DeviceResponse:
    return DeviceResponse(
        id=device.id,
        name=device.name,
        last_cursor=device.last_cursor,
        last_synced_version=device.last_synced_version,
        last_seen_at=device.last_seen_at,
        created_at=device.created_at,
        updated_at=device.updated_at,
    )


@app.get("/health")
def health(db: Annotated[Session, Depends(get_db)]) -> dict[str, Any]:
    return {
        "ok": True,
        "server_version": _server_version(db),
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.embedding_model,
    }


@app.post(
    "/people",
    response_model=RegisteredPersonResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_person(
    db: Annotated[Session, Depends(get_db)],
    name: Annotated[str, Form(min_length=1)],
    photo: Annotated[UploadFile, File()],
    external_id: Annotated[str | None, Form()] = None,
    metadata: Annotated[str, Form()] = "{}",
) -> RegisteredPersonResponse:
    image_bytes = await photo.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="photo must not be empty")

    try:
        embedding = generate_embedding(image_bytes, settings)
    except EmbeddingUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    person = Person(
        external_id=external_id,
        name=name.strip(),
        metadata_json=_parse_metadata(metadata),
        embedding_json=embedding.vector,
        embedding_provider=embedding.provider,
        embedding_model=embedding.model,
        embedding_dimension=embedding.dimension,
        sync_version=_next_sync_version(db),
    )
    db.add(person)
    db.commit()
    db.refresh(person)
    return RegisteredPersonResponse.model_validate(_person_response(person).model_dump())


@app.get("/people", response_model=list[PersonResponse])
def list_people(
    db: Annotated[Session, Depends(get_db)],
    include_deleted: bool = False,
) -> list[PersonResponse]:
    statement = select(Person)
    if not include_deleted:
        statement = statement.where(Person.deleted_at.is_(None))

    people = db.scalars(statement.order_by(Person.name)).all()
    return [_person_response(person) for person in people]


@app.get("/devices", response_model=list[DeviceResponse])
def list_devices(db: Annotated[Session, Depends(get_db)]) -> list[DeviceResponse]:
    devices = db.scalars(select(DeviceSyncState).order_by(DeviceSyncState.last_seen_at.desc())).all()
    return [_device_response(device) for device in devices]


@app.delete("/people/{person_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_person(person_id: str, db: Annotated[Session, Depends(get_db)]) -> None:
    person = db.get(Person, person_id)
    if person is None:
        raise HTTPException(status_code=404, detail="person not found")

    if person.deleted_at is None:
        version = _next_sync_version(db)
        person.deleted_at = datetime.now(timezone.utc)
        person.deleted_version = version
        db.commit()


@app.get("/sync", response_model=SyncResponse)
def sync(
    db: Annotated[Session, Depends(get_db)],
    cursor: Annotated[int, Query(ge=0)] = 0,
    device_id: Annotated[str | None, Query(min_length=1)] = None,
    device_name: Annotated[str | None, Query(min_length=1)] = None,
) -> SyncResponse:
    changed_people = db.scalars(
        select(Person)
        .where(Person.deleted_at.is_(None), Person.sync_version > cursor)
        .order_by(Person.sync_version)
    ).all()
    deleted_ids = db.scalars(
        select(Person.id)
        .where(Person.deleted_at.is_not(None), Person.deleted_version > cursor)
        .order_by(Person.deleted_version)
    ).all()
    version = _server_version(db)
    if device_id:
        _record_device_sync(db, device_id, device_name, cursor, version)
        db.commit()

    return SyncResponse(
        server_version=version,
        next_cursor=version,
        device_id=device_id,
        people=[_sync_person(person) for person in changed_people],
        deleted_person_ids=list(deleted_ids),
    )
