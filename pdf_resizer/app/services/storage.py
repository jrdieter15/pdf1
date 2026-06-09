import json
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.fernet import Fernet

from ..core.settings import settings

STORAGE_DIR = Path(settings.storage_dir or Path(tempfile.gettempdir()) / "pdf_resizer_storage")
KEY_FILE = STORAGE_DIR / "storage.key"
DATA_SUFFIX = ".bin"
META_SUFFIX = ".meta"


def _ensure_storage_dir() -> None:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def _load_fernet() -> Fernet:
    _ensure_storage_dir()
    if settings.encryption_key:
        key = settings.encryption_key.encode()
    elif KEY_FILE.exists():
        key = KEY_FILE.read_bytes()
    else:
        key = Fernet.generate_key()
        KEY_FILE.write_bytes(key)
    return Fernet(key)


def _data_path(token: str) -> Path:
    return STORAGE_DIR / f"{token}{DATA_SUFFIX}"


def _meta_path(token: str) -> Path:
    return STORAGE_DIR / f"{token}{META_SUFFIX}"


def cleanup_expired_files() -> None:
    _ensure_storage_dir()
    now = datetime.now(timezone.utc)
    for meta_path in STORAGE_DIR.glob(f"*{META_SUFFIX}"):
        try:
            metadata = json.loads(meta_path.read_text())
            expires_at = datetime.fromisoformat(metadata["expires_at"])
        except Exception:
            meta_path.unlink(missing_ok=True)
            continue
        if expires_at <= now:
            data_path = _data_path(meta_path.stem)
            data_path.unlink(missing_ok=True)
            meta_path.unlink(missing_ok=True)


def store_temporary_file(data: bytes, ttl_seconds: int | None = None, suffix: str = ".pdf") -> str:
    _ensure_storage_dir()
    if ttl_seconds is None:
        ttl_seconds = settings.shared_link_ttl_seconds
    token = uuid.uuid4().hex
    expires_at = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(seconds=ttl_seconds)
    encrypted = _load_fernet().encrypt(data)
    _data_path(token).write_bytes(encrypted)
    _meta_path(token).write_text(json.dumps({
        "expires_at": expires_at.isoformat(),
        "suffix": suffix,
        "created_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }))
    cleanup_expired_files()
    return token


def retrieve_temporary_file(token: str) -> bytes | None:
    cleanup_expired_files()
    data_path = _data_path(token)
    meta_path = _meta_path(token)
    if not data_path.exists() or not meta_path.exists():
        return None
    encrypted = data_path.read_bytes()
    return _load_fernet().decrypt(encrypted)


def get_share_info(token: str) -> dict | None:
    meta_path = _meta_path(token)
    if not meta_path.exists():
        return None
    metadata = json.loads(meta_path.read_text())
    return metadata
