from dataclasses import dataclass
from hashlib import sha256
from math import sqrt
from tempfile import NamedTemporaryFile

from .config import Settings


class EmbeddingUnavailableError(RuntimeError):
    """Raised when the configured embedding backend cannot generate vectors."""


@dataclass(frozen=True)
class EmbeddingResult:
    vector: list[float]
    provider: str
    model: str

    @property
    def dimension(self) -> int:
        return len(self.vector)


def _normalize(values: list[float]) -> list[float]:
    length = sqrt(sum(value * value for value in values))
    if length == 0:
        raise EmbeddingUnavailableError("embedding vector has zero magnitude")
    return [value / length for value in values]


def _deterministic_embedding(image_bytes: bytes, settings: Settings) -> EmbeddingResult:
    """Small local provider for tests/dev; not suitable for real recognition."""

    values: list[float] = []
    seed = sha256(settings.embedding_model.encode("utf-8") + image_bytes).digest()
    block = seed

    while len(values) < settings.embedding_dimension:
        block = sha256(block + image_bytes).digest()
        for index in range(0, len(block), 4):
            integer = int.from_bytes(block[index : index + 4], "big", signed=False)
            values.append((integer / 0xFFFFFFFF) * 2 - 1)
            if len(values) == settings.embedding_dimension:
                break

    return EmbeddingResult(
        vector=_normalize(values),
        provider="deterministic",
        model=settings.embedding_model,
    )


def _deepface_embedding(image_bytes: bytes, settings: Settings) -> EmbeddingResult:
    try:
        from deepface import DeepFace
    except ImportError as exc:
        raise EmbeddingUnavailableError(
            "DeepFace is not installed. Install backend/requirements-deepface.txt "
            "or set FRS_EMBEDDING_PROVIDER=deterministic for local development."
        ) from exc

    with NamedTemporaryFile(suffix=".jpg") as image_file:
        image_file.write(image_bytes)
        image_file.flush()
        representations = DeepFace.represent(
            img_path=image_file.name,
            model_name=settings.embedding_model,
            enforce_detection=True,
        )

    if not representations:
        raise EmbeddingUnavailableError("DeepFace did not return an embedding")

    embedding = representations[0].get("embedding")
    if not isinstance(embedding, list):
        raise EmbeddingUnavailableError("DeepFace returned an invalid embedding payload")

    return EmbeddingResult(
        vector=_normalize([float(value) for value in embedding]),
        provider="deepface",
        model=settings.embedding_model,
    )


def generate_embedding(image_bytes: bytes, settings: Settings) -> EmbeddingResult:
    if settings.embedding_provider == "deepface":
        return _deepface_embedding(image_bytes, settings)
    return _deterministic_embedding(image_bytes, settings)
