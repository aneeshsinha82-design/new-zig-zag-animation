from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import cv2


class VideoProcessingError(RuntimeError):
    """Raised when a video cannot be processed."""


def require_ffmpeg() -> tuple[str, str]:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise VideoProcessingError(
            "FFmpeg and FFprobe are required. Install FFmpeg and add it to PATH."
        )
    return ffmpeg, ffprobe


def probe_video(path: Path) -> tuple[float, int, int]:
    _, ffprobe = require_ffmpeg()
    command = [
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate",
        "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1",
        str(path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise VideoProcessingError(result.stderr.strip() or "Could not read video metadata.")

    values: dict[str, str] = {}
    for line in result.stdout.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value

    try:
        width = int(values["width"])
        height = int(values["height"])
        numerator, denominator = values["r_frame_rate"].split("/", 1)
        fps = float(numerator) / float(denominator)
    except (KeyError, ValueError, ZeroDivisionError) as exc:
        raise VideoProcessingError("Unsupported or invalid video stream.") from exc

    if width < 1 or height < 1 or fps <= 0:
        raise VideoProcessingError("Video metadata is invalid.")
    return fps, width, height


def cartoonize_frame(
    frame,
    smoothing: int = 7,
    color_levels: int = 8,
    edge_strength: int = 2,
):
    smoothing = max(1, min(int(smoothing), 15))
    if smoothing % 2 == 0:
        smoothing += 1
    color_levels = max(2, min(int(color_levels), 24))
    edge_strength = max(0, min(int(edge_strength), 5))

    smooth = cv2.bilateralFilter(frame, d=9, sigmaColor=40 + smoothing * 8,
                                 sigmaSpace=40 + smoothing * 8)
    step = max(1, 256 // color_levels)
    quantized = (smooth // step) * step
    if edge_strength == 0:
        return quantized

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.medianBlur(gray, 5)
    edges = cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY,
        9, 2 + edge_strength,
    )
    edges = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
    return cv2.bitwise_and(quantized, edges)


def process_video(
    source: Path,
    output: Path,
    work_dir: Path,
    smoothing: int,
    color_levels: int,
    edge_strength: int,
    scale: float,
) -> None:
    ffmpeg, _ = require_ffmpeg()
    work_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = work_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    fps, original_width, original_height = probe_video(source)
    scale = max(0.25, min(float(scale), 1.0))
    width = max(2, int(original_width * scale) // 2 * 2)
    height = max(2, int(original_height * scale) // 2 * 2)

    extract = [
        ffmpeg, "-y", "-i", str(source), "-map", "0:v:0",
        "-vf", f"scale={width}:{height}", "-vsync", "0",
        str(frames_dir / "frame_%08d.png"),
    ]
    result = subprocess.run(extract, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise VideoProcessingError(result.stderr[-2000:] or "Frame extraction failed.")

    frame_paths = sorted(frames_dir.glob("frame_*.png"))
    if not frame_paths:
        raise VideoProcessingError("No video frames were extracted.")

    for frame_path in frame_paths:
        frame = cv2.imread(str(frame_path))
        if frame is None:
            raise VideoProcessingError(f"Could not read extracted frame: {frame_path.name}")
        stylized = cartoonize_frame(frame, smoothing, color_levels, edge_strength)
        if not cv2.imwrite(str(frame_path), stylized):
            raise VideoProcessingError(f"Could not write processed frame: {frame_path.name}")

    silent_output = work_dir / "silent.mp4"
    encode = [
        ffmpeg, "-y", "-framerate", f"{fps:.8f}",
        "-i", str(frames_dir / "frame_%08d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
        str(silent_output),
    ]
    result = subprocess.run(encode, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise VideoProcessingError(result.stderr[-2000:] or "Video encoding failed.")

    # Map the processed video and, when present, the source audio.
    mux = [
        ffmpeg, "-y", "-i", str(silent_output), "-i", str(source),
        "-map", "0:v:0", "-map", "1:a?",
        "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart",
        str(output),
    ]
    result = subprocess.run(mux, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        # Some sources have audio streams that cannot be muxed; return silent video.
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(silent_output, output)
