import numpy as np
import pytest

from app.repositories.database import Database
from app.repositories.settings_repository import SettingsRepository
from app.repositories.thesis_repository import ThesisRepository
from app.repositories.vector_index import IndexMeta, VectorIndex, VectorIndexStore
from app.schemas.thesis import ThesisStatus
from tests.factories import make_fields


@pytest.fixture
def repository(tmp_path):
    return ThesisRepository(Database(tmp_path / "theses.db"))


def test_insert_assigns_numbers_and_lists_only_approved(repository):
    first = repository.insert(make_fields(), ThesisStatus.APPROVED)
    repository.insert(make_fields("別の卒論"), ThesisStatus.PENDING)
    assert first.id == "T001"
    assert [thesis.id for thesis in repository.list_by_status()] == ["T001"]
    assert len(repository.list_by_status(None)) == 2


def test_deleted_number_is_not_reused(repository):
    repository.insert(make_fields(), ThesisStatus.APPROVED)
    second = repository.insert(make_fields("二つ目"), ThesisStatus.APPROVED)
    assert repository.delete([second.id]) == 1
    assert repository.insert(make_fields("三つ目"), ThesisStatus.APPROVED).id == "T003"


def test_update_changes_fields_and_rejects_unknown_columns(repository):
    thesis = repository.insert(make_fields(), ThesisStatus.APPROVED)
    repository.update(thesis.id, {"title": "直した題", "restricted": True})
    stored = repository.get(thesis.id)
    assert stored is not None and stored.title == "直した題" and stored.restricted
    with pytest.raises(ValueError):
        repository.update(thesis.id, {"id": "T999"})


def test_settings_round_trip(tmp_path):
    settings = SettingsRepository(Database(tmp_path / "theses.db"))
    assert settings.get("model", "既定") == "既定"
    settings.set("model", "a")
    settings.set("model", "b")
    assert settings.get("model") == "b"


def test_vector_index_round_trip(tmp_path):
    store = VectorIndexStore(tmp_path / "index")
    assert store.load() is None
    meta = IndexMeta(ids=["T001"], model="m", content_hash="h", created_at="now")
    store.save(VectorIndex(np.array([[1.0, 0.0]], dtype=np.float32), meta))
    loaded = store.load()
    assert loaded is not None and loaded.position("T001") == 0 and loaded.position("T9") is None
    store.remove()
    assert store.load() is None
