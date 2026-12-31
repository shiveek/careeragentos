import os
import tempfile
import pytest
from app.services.storage import LocalArtifactStorage, S3ArtifactStorage, get_storage
from app.core.config import settings

def test_local_artifact_storage():
    with tempfile.TemporaryDirectory() as tmpdir:
        storage = LocalArtifactStorage(base_dir=tmpdir)
        object_key = "user_1/test_resume.pdf"
        data = b"%PDF-1.4 Mock PDF Content"

        # 1. Put
        stored_key = storage.put(object_key, data)
        assert stored_key == object_key

        # 2. Exists
        assert storage.exists(object_key) is True
        assert storage.exists("non_existent_key.pdf") is False

        # 3. Get
        content = storage.get(object_key)
        assert content == data

        # 4. Generate URL
        url = storage.generate_download_url(object_key)
        assert object_key in url

        # 5. Delete
        deleted = storage.delete(object_key)
        assert deleted is True
        assert storage.exists(object_key) is False

def test_s3_artifact_storage_fallback():
    # S3ArtifactStorage fallback to local when AWS credentials are not configured
    storage = S3ArtifactStorage()
    object_key = "test_user/fallback.pdf"
    data = b"%PDF-1.4 Fallback Data"

    stored_key = storage.put(object_key, data)
    assert stored_key == object_key
    assert storage.exists(object_key) is True
    assert storage.get(object_key) == data
    assert storage.delete(object_key) is True

def test_get_storage_factory():
    storage = get_storage()
    assert isinstance(storage, (LocalArtifactStorage, S3ArtifactStorage))
