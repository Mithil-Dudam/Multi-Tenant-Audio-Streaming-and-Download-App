# Music Downloader Web App

A full-stack web application that allows users to download audio from YouTube videos by pasting links. Built with FastAPI (Python) for the backend and Next.js (React) for the frontend.

---

## Features
- Paste multiple YouTube video links and download their audio as MP3 files.
- Batch download: All songs are zipped and downloaded in one click.
- Session-based: Each user gets a unique session for their downloads.
- Clean-up: Downloaded files are automatically deleted from the server after download.

---

## Tech Stack
- **Backend:** FastAPI, yt-dlp, ffmpeg, Python 3.12
- **Frontend:** Next.js (React), Tailwind CSS
- **Containerization:** Docker, Docker Compose

---

## Project Structure

```
.
├── app/                # FastAPI backend
│   ├── main.py
│   ├── routes/
│   ├── services/
│   ├── schemas/
│   └── utils.py
├── app_ui/             # Next.js frontend
│   ├── app/
│   ├── package.json
│   └── ...
├── requirements.txt    # Python dependencies
├── pyproject.toml      # Python project config
├── Dockerfile          # Backend Dockerfile
├── docker-compose.yaml # Multi-service orchestration
└── README.md           # This file
```

---

## Getting Started

### Prerequisites
- Docker & Docker Compose (recommended)
- Or: Python 3.12, Node.js 20, npm

### 1. Clone the repository
```bash
git clone https://github.com/Mithil-Dudam/Music-Downloader.git
cd Music-Downloader
```

### 2. Build and run with Docker Compose
```bash
docker-compose up --build
```
- Backend: http://localhost:8000
- Frontend: http://localhost:3000

### 3. Or run locally (without Docker)
#### Backend
```bash
cd app
uvicorn main:app --reload
```
#### Frontend
```bash
cd app_ui
npm install
npm run dev
```

---

## Usage
1. Open the frontend at http://localhost:3000
2. Paste YouTube video links (one per line)
3. Click "Download"
4. The zip file will be downloaded automatically
5. Extract the zip file to access your MP3 files

---

## Environment & Configuration
- Backend uses ffmpeg and yt-dlp for audio extraction
- All temporary files are cleaned up automatically

---

## Development Notes
- Python dependencies managed with `pyproject.toml` and `uv pip compile` for `requirements.txt`
- Node dependencies managed with `npm`
- See `.dockerignore` and `.gitignore` for ignored files