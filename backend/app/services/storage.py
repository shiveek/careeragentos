import os
from abc import ABC, abstractmethod

from app.core.config import settings


class ArtifactStorage(ABC):
    @abstractmethod
    def put(self, object_key: str, data: bytes, content_type: str = "application/pdf") -> str:
        """Store bytes at object_key and return the storage key/identifier."""
        pass

    @abstractmethod
    def get(self, object_key: str) -> bytes:
        """Retrieve binary content stored at object_key."""
        pass

    @abstractmethod
    def delete(self, object_key: str) -> bool:
        """Delete file/object stored at object_key."""
        pass

    @abstractmethod
    def exists(self, object_key: str) -> bool:
        """Check if object_key exists in storage."""
        pass

    @abstractmethod
    def generate_download_url(self, object_key: str, expires_in: int = 3600) -> str:
        """Generate a public or presigned download URL."""
        pass


class LocalArtifactStorage(ArtifactStorage):
    def __init__(self, base_dir: str | None = None):
        if base_dir is None:
            self.base_dir = os.path.join(os.getcwd(), "storage", "resume_artifacts")
        else:
            self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def _full_path(self, object_key: str) -> str:
        from pathlib import Path

        base_path = Path(self.base_dir).resolve()
        if not object_key or os.path.isabs(object_key) or object_key.startswith(("/", "\\")):
            raise ValueError(f"Invalid object key: {object_key!r}")
        normalized = object_key.replace("\\", "/").lstrip("/")
        candidate = (base_path / normalized).resolve()
        if not candidate.is_relative_to(base_path) or candidate == base_path:
            raise ValueError(f"Invalid object key (path traversal detected): {object_key!r}")
        return str(candidate)

    def put(self, object_key: str, data: bytes, content_type: str = "application/pdf") -> str:
        path = self._full_path(object_key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return object_key

    def get(self, object_key: str) -> bytes:
        path = self._full_path(object_key)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Local artifact not found: {object_key}")
        with open(path, "rb") as f:
            return f.read()

    def delete(self, object_key: str) -> bool:
        path = self._full_path(object_key)
        if os.path.exists(path):
            try:
                os.remove(path)
                return True
            except OSError:
                return False
        return False

    def exists(self, object_key: str) -> bool:
        return os.path.exists(self._full_path(object_key))

    def generate_download_url(self, object_key: str, expires_in: int = 3600) -> str:
        return f"/api/v1/resume-artifacts/download-key/{object_key}"


class S3ArtifactStorage(ArtifactStorage):
    def __init__(self):
        self.endpoint_url = settings.s3_endpoint_url
        self.bucket = settings.s3_bucket_name
        self.access_key = settings.s3_access_key_id
        self.secret_key = settings.s3_secret_access_key
        self.region = settings.s3_region_name
        self._fallback_local = LocalArtifactStorage()

    def _get_client(self):
        try:
            import boto3
            return boto3.client(
                "s3",
                endpoint_url=self.endpoint_url,
                aws_access_key_id=self.access_key,
                aws_secret_access_key=self.secret_key,
                region_name=self.region,
            )
        except ImportError:
            return None

    def put(self, object_key: str, data: bytes, content_type: str = "application/pdf") -> str:
        client = self._get_client()
        if client and self.access_key and self.secret_key:
            client.put_object(
                Bucket=self.bucket,
                Key=object_key,
                Body=data,
                ContentType=content_type,
            )
            return object_key
        return self._fallback_local.put(object_key, data, content_type)

    def get(self, object_key: str) -> bytes:
        client = self._get_client()
        if client and self.access_key and self.secret_key:
            try:
                response = client.get_object(Bucket=self.bucket, Key=object_key)
                return response["Body"].read()
            except Exception:
                pass
        return self._fallback_local.get(object_key)

    def delete(self, object_key: str) -> bool:
        client = self._get_client()
        if client and self.access_key and self.secret_key:
            try:
                client.delete_object(Bucket=self.bucket, Key=object_key)
                return True
            except Exception:
                pass
        return self._fallback_local.delete(object_key)

    def exists(self, object_key: str) -> bool:
        client = self._get_client()
        if client and self.access_key and self.secret_key:
            try:
                client.head_object(Bucket=self.bucket, Key=object_key)
                return True
            except Exception:
                return False
        return self._fallback_local.exists(object_key)

    def generate_download_url(self, object_key: str, expires_in: int = 3600) -> str:
        client = self._get_client()
        if client and self.access_key and self.secret_key:
            try:
                url = client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": self.bucket, "Key": object_key},
                    ExpiresIn=expires_in,
                )
                return url
            except Exception:
                pass
        return self._fallback_local.generate_download_url(object_key, expires_in)


def get_storage() -> ArtifactStorage:
    if settings.storage_provider == "s3":
        return S3ArtifactStorage()
    return LocalArtifactStorage()
