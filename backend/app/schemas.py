from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PersonResponse(BaseModel):
    id: str
    external_id: str | None
    name: str
    metadata: dict[str, Any]
    embedding_model: str
    embedding_provider: str
    embedding_dimension: int
    sync_version: int
    updated_at: datetime
    deleted: bool


class RegisteredPersonResponse(PersonResponse):
    pass


class SyncPerson(BaseModel):
    id: str
    external_id: str | None
    name: str
    metadata: dict[str, Any]
    embedding: list[float] = Field(..., description="L2-normalized face embedding")
    embedding_model: str
    embedding_provider: str
    embedding_dimension: int
    sync_version: int
    updated_at: datetime


class SyncResponse(BaseModel):
    server_version: int
    next_cursor: int
    device_id: str | None = None
    people: list[SyncPerson]
    deleted_person_ids: list[str]


class DeviceResponse(BaseModel):
    id: str
    name: str | None
    last_cursor: int
    last_synced_version: int
    last_seen_at: datetime
    created_at: datetime
    updated_at: datetime
