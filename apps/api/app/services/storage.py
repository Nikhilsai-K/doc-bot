"""S3 / MinIO storage client for saved documents (saved-to-library only).

Ephemeral documents never hit S3.
"""

from __future__ import annotations

import contextlib
from functools import lru_cache
from uuid import UUID

import boto3
from botocore.client import Config

from ..config import get_settings


@lru_cache(maxsize=1)
def get_s3():
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
        config=Config(signature_version="s3v4"),
    )


def _key_for(user_id: UUID, document_id: UUID, ext: str) -> str:
    return f"users/{user_id}/docs/{document_id}.{ext.lstrip('.')}"


def put_document_bytes(user_id: UUID, document_id: UUID, data: bytes, ext: str) -> str:
    settings = get_settings()
    key = _key_for(user_id, document_id, ext)
    get_s3().put_object(
        Bucket=settings.s3_bucket,
        Key=key,
        Body=data,
        ServerSideEncryption="AES256",
        ContentType="application/pdf" if ext.lower() == "pdf" else "application/octet-stream",
    )
    return key


def delete_document_key(key: str) -> None:
    settings = get_settings()
    with contextlib.suppress(Exception):
        # Best effort; the Celery cleanup task will retry.
        get_s3().delete_object(Bucket=settings.s3_bucket, Key=key)


def presign_download(key: str, expires: int = 300) -> str:
    settings = get_settings()
    return get_s3().generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.s3_bucket, "Key": key},
        ExpiresIn=expires,
    )
