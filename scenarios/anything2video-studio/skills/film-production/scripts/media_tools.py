"""Select a modern local FFmpeg without changing the user's global environment."""
import os
from pathlib import Path
import re
import shutil
import subprocess
from studio_runtime import ROOT


def ffmpeg_binary():
    configured = os.environ.get("FFMPEG_BINARY")
    if configured:
        return configured
    system = shutil.which("ffmpeg")
    if system:
        version = subprocess.run([system, "-version"], capture_output=True, text=True, timeout=10).stdout
        match = re.search(r"ffmpeg version (\d+)", version)
        if match and int(match[1]) >= 4:
            return system
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        binaries = sorted((ROOT/".venv/lib").glob("python*/site-packages/imageio_ffmpeg/binaries/ffmpeg-*"))
        if binaries:
            return str(binaries[-1])
    raise RuntimeError("FFmpeg 4+ is required. Install this project's requirements in .venv or set FFMPEG_BINARY.")
