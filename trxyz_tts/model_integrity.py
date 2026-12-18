"""Offline model integrity checks; no downloads or model execution."""
import hashlib
import hmac
import re
from pathlib import Path

def verify_model(root, relative_path, sha256, size_bytes):
    if not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", sha256):
        raise ValueError("Expected SHA-256 digest")
    if type(size_bytes) is not int or size_bytes < 0:
        raise ValueError("Invalid expected size")
    root = Path(root).resolve(strict=True)
    relative = Path(relative_path)
    if relative.is_absolute() or relative.drive or ".." in relative.parts:
        raise ValueError("Model path must be relative and contained")
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Model path is not a contained file")
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            total += len(chunk)
            if total > size_bytes:
                return False
            digest.update(chunk)
    return total == size_bytes and hmac.compare_digest(digest.hexdigest(), sha256.lower())