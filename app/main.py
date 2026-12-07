from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.pipeline import VideoProcessingError, process_video, probe_video

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_UPLOAD_BYTES = 500 * 1024 * 1024
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi"}

app = FastAPI(title="Zig-Zag Animation", version="0.1.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "project": "Zig-Zag Animation"}


@app.post("/api/process")
async def process(
    video: UploadFile = File(...),
    smoothing: int = Form(7),
    color_levels: int = Form(8),
    edge_strength: int = Form(2),
    scale: float = Form(1.0),
):
    suffix = Path(video.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Unsupported file type. Upload MP4, MOV, MKV, WEBM, or AVI.")

    job_id = uuid.uuid4().hex
    job_dir = UPLOAD_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    source = job_dir / f"source{suffix}"
    output = job_dir / "zigzag-animation.mp4"

    total = 0
    try:
        with source.open("wb") as destination:
            while chunk := await video.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "Video is larger than the 500 MB upload limit.")
                destination.write(chunk)

        try:
            probe_video(source)
        except VideoProcessingError as exc:
            raise HTTPException(400, str(exc)) from exc

        process_video(
            source, output, job_dir / "work",
            smoothing=smoothing,
            color_levels=color_levels,
            edge_strength=edge_strength,
            scale=scale,
        )
        return FileResponse(
            output,
            media_type="video/mp4",
            filename="zigzag-animation.mp4",
            background=None,
        )
    except HTTPException:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
    except VideoProcessingError as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(500, f"Processing failed: {exc}") from exc
    finally:
        await video.close()
