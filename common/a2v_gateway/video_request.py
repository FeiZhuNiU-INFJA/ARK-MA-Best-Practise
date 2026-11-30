"""Classify registered media using its type and filename."""
import mimetypes
from pathlib import Path


def is_video_file(filename, mime_type=None):
    media_type = (mime_type or "").partition(";")[0].strip().lower()
    if media_type and media_type != "application/octet-stream":
        return media_type.startswith("video/")
    # Only inspect the suffix; signed URLs and compressed archives are not media names.
    suffix = Path(filename or "").suffix.lower()
    return (mimetypes.guess_type("output" + suffix)[0] or "").startswith("video/")
