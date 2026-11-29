import os
import re
import uuid
import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv
from fastapi import HTTPException, UploadFile

load_dotenv()


def _get_env(name: str) -> str:
    return os.getenv(name, "").strip()


def _require_env(name: str) -> str:
    val = _get_env(name)
    if not val:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {name}")
    return val


def _resolve_endpoint_url() -> str:
    endpoint = _get_env("R2_ENDPOINT_URL").rstrip("/")
    if endpoint:
        return endpoint
    account_id = _require_env("R2_ACCOUNT_ID")
    return f"https://{account_id}.r2.cloudflarestorage.com"


def _sanitize_folder(folder: str) -> str:
    cleaned = (folder or "").strip().strip("/")
    if not cleaned or ".." in cleaned or not re.fullmatch(r"[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*", cleaned):
        raise HTTPException(status_code=400, detail="Carpeta de destino inválida")
    return cleaned


def _sanitize_extension(filename: str) -> str:
    _, ext = os.path.splitext(filename or "")
    ext = ext.lower()
    if not re.fullmatch(r"\.[a-z0-9]{1,8}", ext):
        raise HTTPException(status_code=400, detail="Extensión de archivo no válida")
    return ext


def _allowed_mime_types() -> set[str]:
    raw = _require_env("R2_ALLOWED_MIME_TYPES")
    return {item.strip().lower() for item in raw.split(",") if item.strip()}


def _max_file_bytes() -> int:
    raw_mb = _require_env("R2_MAX_UPLOAD_MB")
    try:
        mb = float(raw_mb)
    except ValueError as exc:
        raise RuntimeError("R2_MAX_UPLOAD_MB debe ser numérico") from exc
    if mb <= 0:
        raise RuntimeError("R2_MAX_UPLOAD_MB debe ser mayor que 0")
    return int(mb * 1024 * 1024)


def get_r2_client():
    return boto3.client(
        "s3",
        endpoint_url=_resolve_endpoint_url(),
        aws_access_key_id=_require_env("R2_ACCESS_KEY_ID"),
        aws_secret_access_key=_require_env("R2_SECRET_ACCESS_KEY"),
        config=Config(signature_version="s3v4"),
        region_name="auto",
    )


async def upload_to_r2(upload_file: UploadFile, folder: str) -> str | None:
    if not upload_file or not upload_file.filename:
        return None

    safe_folder = _sanitize_folder(folder)
    safe_ext = _sanitize_extension(upload_file.filename)
    allowed_mimes = _allowed_mime_types()
    max_bytes = _max_file_bytes()

    content_type = (upload_file.content_type or "").strip().lower()
    if content_type not in allowed_mimes:
        raise HTTPException(status_code=415, detail="Tipo de archivo no permitido")

    data = await upload_file.read(max_bytes + 1)
    if not data:
        return None
    if len(data) > max_bytes:
        raise HTTPException(status_code=413, detail="Archivo excede el límite permitido")

    bucket_name = _require_env("R2_BUCKET_NAME")
    public_url = _require_env("R2_PUBLIC_URL").rstrip("/")
    object_key = f"{safe_folder}/{uuid.uuid4().hex}{safe_ext}"

    try:
        client = get_r2_client()
        client.put_object(
            Bucket=bucket_name,
            Key=object_key,
            Body=data,
            ContentType=content_type,
        )
    except (BotoCoreError, ClientError) as exc:
        detail_msg = f"Error al subir archivo a R2: {exc}"
        print(detail_msg)
        raise HTTPException(status_code=502, detail=detail_msg) from exc
    finally:
        await upload_file.close()

    return f"{public_url}/{object_key}"


def delete_from_r2(file_url: str) -> bool:
    if not file_url:
        return False

    public_prefix = _require_env("R2_PUBLIC_URL").rstrip("/") + "/"
    if not file_url.startswith(public_prefix):
        return False

    object_key = file_url.removeprefix(public_prefix)
    if not object_key or ".." in object_key:
        return False

    bucket_name = _require_env("R2_BUCKET_NAME")
    try:
        client = get_r2_client()
        client.delete_object(Bucket=bucket_name, Key=object_key)
        return True
    except (BotoCoreError, ClientError):
        return False