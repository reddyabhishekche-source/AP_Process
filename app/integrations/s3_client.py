"""
Storage client — S3 or local filesystem shim for development.
"""

import os
import uuid
from pathlib import Path

from app.core.config import settings


def _local_path(key: str) -> Path:
    base = Path(settings.local_storage_path)
    base.mkdir(parents=True, exist_ok=True)
    return base / key.replace("/", "_")


def upload_file(data: bytes, filename: str, content_type: str) -> str:
    """Upload file and return the storage key."""
    ext = filename.rsplit(".", 1)[-1] if "." in filename else "bin"
    key = f"invoices/{uuid.uuid4().hex}.{ext}"

    if settings.storage_backend == "s3":
        import boto3

        s3 = boto3.client(
            "s3",
            region_name=settings.s3_region,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
        )
        s3.put_object(
            Bucket=settings.s3_bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
    else:
        _local_path(key).write_bytes(data)

    return key


def download_file(key: str) -> bytes:
    if settings.storage_backend == "s3":
        import boto3

        s3 = boto3.client(
            "s3",
            region_name=settings.s3_region,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
        )
        response = s3.get_object(Bucket=settings.s3_bucket, Key=key)
        return response["Body"].read()
    else:
        return _local_path(key).read_bytes()


def generate_presigned_url(key: str, expires_in: int = 3600) -> str:
    if settings.storage_backend == "s3":
        import boto3

        s3 = boto3.client(
            "s3",
            region_name=settings.s3_region,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
        )
        return s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": settings.s3_bucket, "Key": key},
            ExpiresIn=expires_in,
        )
    return f"/documents/download/{key}"
