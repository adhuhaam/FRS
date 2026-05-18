import importlib

from fastapi.testclient import TestClient


def _client(monkeypatch, tmp_path) -> TestClient:
    db_path = tmp_path / "frs-test.db"
    monkeypatch.setenv("FRS_DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setenv("FRS_EMBEDDING_PROVIDER", "deterministic")

    import app.config
    import app.database
    import app.main

    app.config.get_settings.cache_clear()
    importlib.reload(app.database)
    importlib.reload(app.main)
    return TestClient(app.main.app)


def test_register_sync_and_delete_person(monkeypatch, tmp_path):
    with _client(monkeypatch, tmp_path) as client:
        response = client.post(
            "/people",
            data={
                "name": "Ada Lovelace",
                "external_id": "employee-1",
                "metadata": '{"department": "engineering"}',
            },
            files={"photo": ("face.jpg", b"fake-face-photo", "image/jpeg")},
        )

        assert response.status_code == 201
        registered = response.json()
        assert registered["name"] == "Ada Lovelace"
        assert registered["embedding_model"] == "ArcFace"
        assert registered["embedding_dimension"] == 512

        sync_response = client.get("/sync?cursor=0&device_id=device-1&device_name=Gate%20Phone")
        assert sync_response.status_code == 200
        sync_payload = sync_response.json()
        assert sync_payload["server_version"] == 1
        assert sync_payload["next_cursor"] == 1
        assert sync_payload["device_id"] == "device-1"
        assert len(sync_payload["people"]) == 1
        assert len(sync_payload["people"][0]["embedding"]) == 512
        assert sync_payload["deleted_person_ids"] == []

        devices_response = client.get("/devices")
        assert devices_response.status_code == 200
        devices_payload = devices_response.json()
        assert len(devices_payload) == 1
        assert devices_payload[0]["id"] == "device-1"
        assert devices_payload[0]["name"] == "Gate Phone"
        assert devices_payload[0]["last_cursor"] == 0
        assert devices_payload[0]["last_synced_version"] == 1

        delete_response = client.delete(f"/people/{registered['id']}")
        assert delete_response.status_code == 204

        incremental_sync = client.get("/sync?cursor=1")
        assert incremental_sync.status_code == 200
        incremental_payload = incremental_sync.json()
        assert incremental_payload["server_version"] == 2
        assert incremental_payload["people"] == []
        assert incremental_payload["deleted_person_ids"] == [registered["id"]]


def test_registration_rejects_invalid_metadata(monkeypatch, tmp_path):
    with _client(monkeypatch, tmp_path) as client:
        response = client.post(
            "/people",
            data={"name": "Grace Hopper", "metadata": "not-json"},
            files={"photo": ("face.jpg", b"fake-face-photo", "image/jpeg")},
        )

        assert response.status_code == 400
        assert response.json()["detail"] == "metadata must be valid JSON"
