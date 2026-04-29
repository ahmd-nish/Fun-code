"""File storage integration — local filesystem or S3."""

import uuid
from pathlib import Path

import structlog

from src.config.settings import settings

log = structlog.get_logger()


class StorageService:
    """Upload and retrieve files from local disk or S3.

    Controlled by STORAGE_BACKEND env var:
      - "local"  → writes to STORAGE_LOCAL_PATH
      - "s3"     → uploads to AWS_BUCKET_NAME
    """

    async def upload(
        self,
        content: bytes,
        *,
        filename: str,
        content_type: str = "application/octet-stream",
        folder: str = "uploads",
    ) -> str:
        """Upload a file and return its storage key (path or S3 key).

        Args:
            content: Raw file bytes.
            filename: Original filename — used to derive the extension.
            content_type: MIME type of the file.
            folder: Sub-folder / prefix to organise files.

        Returns:
            The storage key that can be passed to `url()` to retrieve the file.
        """
        ext = Path(filename).suffix
        key = f"{folder}/{uuid.uuid4().hex}{ext}"

        if settings.STORAGE_BACKEND == "s3":
            return await self._upload_s3(content, key=key, content_type=content_type)

        return await self._upload_local(content, key=key)

    async def url(self, key: str, *, expires_in: int = 3600) -> str:
        """Return a URL to access the stored file.

        Args:
            key: The storage key returned by `upload()`.
            expires_in: Pre-signed URL expiry in seconds (S3 only).
        """
        if settings.STORAGE_BACKEND == "s3":
            return await self._presigned_url(key, expires_in=expires_in)

        return f"/files/{key}"

    async def delete(self, key: str) -> None:
        if settings.STORAGE_BACKEND == "s3":
            await self._delete_s3(key)
        else:
            path = Path(settings.STORAGE_LOCAL_PATH) / key
            path.unlink(missing_ok=True)

    # ── Local ─────────────────────────────────────────────────────────────────
    async def _upload_local(self, content: bytes, *, key: str) -> str:
        dest = Path(settings.STORAGE_LOCAL_PATH) / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        log.debug("storage_local_write", key=key, size=len(content))
        return key

    # ── S3 ────────────────────────────────────────────────────────────────────
    async def _upload_s3(self, content: bytes, *, key: str, content_type: str) -> str:
        import aioboto3  # type: ignore[import]

        session = aioboto3.Session(
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        async with session.client("s3") as s3:
            await s3.put_object(
                Bucket=settings.AWS_BUCKET_NAME,
                Key=key,
                Body=content,
                ContentType=content_type,
            )
        log.debug("storage_s3_upload", key=key)
        return key

    async def _presigned_url(self, key: str, *, expires_in: int) -> str:
        import aioboto3  # type: ignore[import]

        session = aioboto3.Session(
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        async with session.client("s3") as s3:
            return await s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": settings.AWS_BUCKET_NAME, "Key": key},
                ExpiresIn=expires_in,
            )

    async def _delete_s3(self, key: str) -> None:
        import aioboto3  # type: ignore[import]

        session = aioboto3.Session(
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        async with session.client("s3") as s3:
            await s3.delete_object(Bucket=settings.AWS_BUCKET_NAME, Key=key)


storage_service = StorageService()
