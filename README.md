# Zig-Zag Animation

A free, local-first starter project for experimenting with converting 3D-rendered video into a stylized 2D animation look.

## Current scope

This repository provides a working foundation, not a finished AI video-to-animation model. The starter app can:
- Upload a video in a local browser interface.
- Extract frames with FFmpeg through a Python backend.
- Apply a configurable cartoon-style image filter to extracted frames.
- Reassemble processed frames into a video while preserving the source frame rate.

The initial filter is a classical computer-vision effect. It does not understand scene geometry, character identity, or motion like a trained animation model would.

## Requirements

- Python 3.10+
- FFmpeg and FFprobe installed and available on your PATH
- A modern desktop browser

No paid API or cloud service is required. All processing is local.

## Quick start

### 1. Install FFmpeg

Install FFmpeg for your operating system and confirm:

```bash
ffmpeg -version
ffprobe -version
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Start the server

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 in your browser.

## Project structure

```text
app/
  main.py              FastAPI app and processing endpoints
  pipeline.py          FFmpeg and OpenCV frame processing
  static/
    index.html         Browser interface
    styles.css
    app.js
uploads/               Temporary input and output files (created at runtime)
requirements.txt
.gitignore
```

## Processing controls

- **Smoothing:** bilateral-filter strength.
- **Color levels:** number of color levels per channel.
- **Edge strength:** intensity of dark outlines.
- **Scale:** output resolution relative to the source.

Large videos can take time and use substantial disk space. Start with a short clip at 720p or lower. Keep the browser tab open while processing.

## Notes and limitations

- This method is a stylized filter, not true 3D reconstruction or hand-drawn animation.
- Results depend on lighting, texture, motion blur, and source resolution.
- Audio is copied from the original video when FFmpeg can read it.
- Uploaded files are processed on the machine running the server. Do not expose this development server publicly without adding authentication, upload limits, and deployment security.

## Roadmap

- [x] Local web interface
- [x] Video upload and validation
- [x] Frame extraction and cartoon-style processing
- [x] Video reassembly and audio preservation
- [ ] Preview a processed frame before rendering
- [ ] Scene-aware temporal consistency
- [ ] Optional AI-based stylization backend
- [ ] Batch jobs and progress reporting

## License

MIT. See [LICENSE](LICENSE).
