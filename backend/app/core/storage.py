import uuid
from datetime import datetime

import boto3

from app.core.config import get_settings


def get_s3_client():
    settings = get_settings()
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key_id,
        aws_secret_access_key=settings.s3_secret_access_key,
        region_name=settings.s3_region,
    )


def build_storage_key(user_id: uuid.UUID, filename: str) -> str:
    date_prefix = datetime.utcnow().strftime("%Y/%m/%d")
    return f"{user_id}/{date_prefix}/{uuid.uuid4()}-{filename}"


def put_object(key: str, body: bytes, content_type: str | None) -> None:
    settings = get_settings()
    client = get_s3_client()
    client.put_object(
        Bucket=settings.s3_bucket,
        Key=key,
        Body=body,
        ContentType=content_type or "application/octet-stream",
    )


def get_object_bytes(key: str) -> bytes:
    settings = get_settings()
    client = get_s3_client()
    response = client.get_object(Bucket=settings.s3_bucket, Key=key)
    return response["Body"].read()
