# Multi-Tenant Audio Streaming and Download App

A full-stack audio queue app for downloading, queuing, streaming, playing, and exporting audio tracks across isolated user sessions. The backend combines FastAPI, asynchronous `yt-dlp` execution, custom in-memory playback state, metadata caching, HTTP byte-range streaming, and per-session export workflows. The frontend provides a React/Vite player interface for starting sessions, loading links, navigating the queue, streaming tracks, removing songs, and downloading ZIP exports.

This project was designed as a backend architecture exercise: instead of relying on third-party queue/cache data structure libraries, the playback queue and metadata buffer are implemented directly in Python to demonstrate control over memory layout, pointer mutation, and request-time performance.

## Features

- **Multi-tenant session isolation** using UUID-based client sessions.
- **Asynchronous audio acquisition** through `yt-dlp` subprocess execution.
- **Global audio de-duplication** by storing downloaded MP3s once in a shared `songs/` asset pool.
- **Custom circular queue playback** with constant-time next/previous pointer movement.
- **Custom LRU metadata cache** to reduce repeated disk reads for MP3 tag extraction.
- **Browser-compatible audio streaming** via `FileResponse`, including HTTP Range support for scrubbing.
- **Per-session ZIP export** with temporary artifact cleanup through FastAPI `BackgroundTasks`.
- **React/Vite browser UI** for queue management, playback controls, and ZIP export.
- **Docker Compose workflow** for running the backend and frontend together.
- **CORS-ready API surface** for local browser-based clients.

## Tech Stack

### Backend

- **FastAPI** - API framework and routing
- **Uvicorn** - ASGI server
- **Python Asyncio** - background lifecycle tasks and subprocess execution
- **yt-dlp** - audio download and extraction
- **Mutagen / EasyID3** - MP3 metadata parsing
- **Pydantic** - request schema validation
- **CORSMiddleware** - browser client integration
- **uv** - Python dependency and environment management

### Frontend and Deployment

- **React** - browser UI
- **TypeScript** - typed frontend implementation
- **Vite** - frontend development server and production build
- **lucide-react** - UI icons
- **Nginx** - static frontend container server
- **Docker Compose** - local multi-container orchestration

## Architecture Overview

### 1. Custom Circular Doubly-Linked List: `MusicQueue`

Each active session owns an in-memory `MusicQueue`, implemented as a circular doubly-linked list without third-party data structure libraries.

The queue supports:

- **O(1) continuous loop playback** through `play_next()` and `play_prev()`.
- **Bidirectional navigation** using `next` and `prev` node pointers.
- **Duplicate healing** by removing an existing song before re-adding it.
- **Boundary healing on deletion**, including head, tail, and current-song updates.
- **Cycle-safe serialization** inside `view_queue()`, which stops once traversal returns to the starting node.

This allows each tenant to maintain independent playback state while keeping queue operations fast and predictable.

### 2. Custom LRU Cache Metadata Buffer: `LRUCache`

Metadata reads can become expensive when every queue view touches the filesystem. To reduce disk access, the backend uses a custom `LRUCache` capped at **10,000 items**.

The cache is implemented with:

- **Dummy sentinel head/tail nodes** to simplify insertion and eviction logic.
- **Hash map lookup** for direct access by song path.
- **Most-recently-used promotion** whenever cached metadata is requested.
- **Least-recently-used eviction** when capacity is exhausted.

Metadata is extracted with Mutagen's `EasyID3`, then buffered so repeated queue renders rarely need to re-read MP3 tags from disk.

### 3. Global Video-ID Asset Pool

Downloaded audio files are stored in a shared `songs/` directory using each track's unique video identifier as the filename:

```text
songs/{video_id}.mp3
```

Before invoking `yt-dlp`, the backend checks:

```python
os.path.exists(output_file)
```

If the file already exists, the server skips the network download and simply attaches the existing asset to the requesting user's queue. This gives the backend global de-duplication across all active tenants while still preserving session-specific ownership in memory.

### 4. Non-Blocking Asynchronous Lifespan Janitor

The application starts a background cleanup task inside FastAPI's lifespan context manager:

```python
cleanup = asyncio.create_task(cleanup_sessions(users))
```

The janitor runs as an idle asynchronous loop, periodically waking to purge expired session state from the global in-memory session dictionary. Current session entries include a `created_at` timestamp and are removed after the configured 24-hour lifecycle window.

This keeps memory bounded for long-running local sessions without blocking request handling.

## API Reference

### `GET /session`

Generates a unique v4 UUID session token.

**Response**

```json
{
  "session_id": "94a536e2-fbe5-4060-bf14-0e68845f94f0"
}
```

The backend does not create a queue at this stage. A tenant queue is initialized lazily when the user first downloads audio.

### `POST /audio/download`

Downloads one or more audio tracks and appends successful results to the tenant's queue.

**Query Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `session_id` | string | Yes | Tenant session identifier |

**Request Body**

```json
{
  "urls": [
    "https://www.youtube.com/watch?v=VIDEO_ID"
  ]
}
```

**Behavior**

1. Extracts the `v` query parameter from each URL.
2. Checks the global `songs/` pool for `{video_id}.mp3`.
3. Skips download on cache hit.
4. Runs an asynchronous `yt-dlp` subprocess on cache miss.
5. Adds successful tracks to the session's `MusicQueue`.
6. Tracks successful and failed URLs separately.

**Response**

```json
{
  "message": "Download process completed",
  "status": {
    "successful": ["https://www.youtube.com/watch?v=VIDEO_ID"],
    "failed": []
  }
}
```

### `GET /audio/export`

Builds and streams a ZIP archive containing the current tenant's downloaded tracks.

**Query Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `session_id` | string | Yes | Tenant session identifier |

**Behavior**

1. Verifies the session has downloaded tracks.
2. Creates an isolated temporary export folder under `users/{session_id}`.
3. Writes the tenant's MP3 files into `audio_downloads.zip`.
4. Streams the archive using `FileResponse`.
5. Registers a `BackgroundTasks` cleanup callback to remove export artifacts.

**Response**

Returns `songs.zip` as `application/zip`.

### `GET /audio/stream/{video_id}`

Streams a single audio file if the requesting session owns the track.

**Path Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `video_id` | string | Yes | Regex-validated track identifier |

**Query Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `session_id` | string | Yes | Tenant session identifier |

**Security and Streaming Behavior**

- Validates `video_id` against a strict regex pattern.
- Confirms the session exists.
- Confirms the session downloaded the requested track.
- Verifies the MP3 exists on disk.
- Streams bytes through `FileResponse`.
- Supports HTTP Range requests through Starlette/FastAPI file streaming, enabling browser audio seeking and scrubbing.

### `POST /music/queue/next`

Moves the tenant's playback pointer forward by one node.

**Query Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `session_id` | string | Yes | Tenant session identifier |

**Response**

```json
{
  "current_song": {
    "song_path": "songs/VIDEO_ID.mp3",
    "metadata": ["Title", "Artist", "Album"]
  }
}
```

### `POST /music/queue/prev`

Moves the tenant's playback pointer backward by one node.

**Query Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `session_id` | string | Yes | Tenant session identifier |

### `POST /music/queue/play`

Sets the tenant's current playback pointer to a specific queued song.

**Query Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `session_id` | string | Yes | Tenant session identifier |
| `song_path` | string | Yes | Queue item path, for example `songs/VIDEO_ID.mp3` |

**Response**

```json
{
  "current_song": {
    "song_path": "songs/VIDEO_ID.mp3",
    "metadata": ["Title", "Artist", "Album"]
  }
}
```

### `DELETE /music/queue/remove/{song_path:path}`

Removes a track from the tenant's circular linked list.

**Path Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `song_path` | string | Yes | Queue item path, for example `songs/VIDEO_ID.mp3` |

**Query Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `session_id` | string | Yes | Tenant session identifier |

The queue heals itself after deletion by reconnecting neighboring nodes and updating the head, tail, or current pointer when needed.

### `GET /music/queue/`

Returns the current serialized queue sequence for a tenant.

**Query Parameters**

| Name | Type | Required | Description |
| --- | --- | --- | --- |
| `session_id` | string | Yes | Tenant session identifier |

**Response**

```json
[
  {
    "song_path": "songs/VIDEO_ID.mp3",
    "metadata": ["Title", "Artist", "Album"]
  }
]
```

## Local Setup

### Prerequisites

- Python 3.12+
- `uv` or a standard Python virtual environment
- Node.js 20+ and npm for frontend development
- Docker and Docker Compose for the container workflow
- `yt-dlp` available through the project dependencies
- FFmpeg installed locally for robust audio extraction

### 1. Clone and enter the project

```bash
git clone <your-repo-url>
cd <your-repo>
```

### 2. Run with Docker Compose

The simplest full-stack workflow starts both services:

```bash
docker compose up --build
```

The app will be available at:

```text
http://127.0.0.1:5173
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Interactive API docs:

```text
http://127.0.0.1:8000/docs
```

Docker Compose mounts these local folders into the backend container:

```text
songs/  -> /workspace/songs
users/  -> /workspace/users
```

### 3. Run locally without Docker

#### Backend dependencies

Using `uv`:

```bash
uv sync
```

Or with `pip`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

#### Run the backend

```bash
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The API will be available at:

```text
http://127.0.0.1:8000
```

Interactive API docs:

```text
http://127.0.0.1:8000/docs
```

#### Frontend dependencies

```bash
cd ui
npm install
```

#### Run the frontend

```bash
npm run dev
```

The frontend development server will be available at:

```text
http://127.0.0.1:5173
```

The UI defaults to the backend API at `http://127.0.0.1:8000` and stores the API base URL and session ID in `localStorage`.

### 4. API smoke test

#### Create a session

```bash
curl http://127.0.0.1:8000/session
```

#### Download audio into a queue

```bash
curl -X POST "http://127.0.0.1:8000/audio/download?session_id=<SESSION_ID>" \
  -H "Content-Type: application/json" \
  -d '{"urls":["https://www.youtube.com/watch?v=VIDEO_ID"]}'
```

#### Stream audio

```bash
curl -I "http://127.0.0.1:8000/audio/stream/VIDEO_ID?session_id=<SESSION_ID>"
```

## Project Structure

```text
app/
  main.py                    # FastAPI app, CORS, lifespan cleanup, router registration
  routes/
    download.py              # Download, export, and stream endpoints
    music.py                 # Queue control endpoints
  schemas/
    audio.py                 # Pydantic request models
  services/
    download_audio.py        # Async yt-dlp subprocess wrapper
    lru_cache.py             # Custom LRU metadata cache
    music_queue.py           # Custom circular doubly-linked playback queue
  utils.py                   # Metadata extraction and cleanup utilities
  Dockerfile                 # Backend container image
ui/
  src/
    App.tsx                  # React application shell and API integration
    main.tsx                 # React entry point
    styles.css               # UI styling
  package.json               # Frontend scripts and dependencies
  vite.config.ts             # Vite configuration
  nginx.conf                 # Static container server config
  Dockerfile                 # Frontend build and Nginx image
docker-compose.yml           # Full-stack local container workflow
songs/                       # Global de-duplicated audio asset pool
users/                       # Temporary per-session export workspaces
```

## Engineering Notes

- `FileResponse` already supports byte-range behavior in modern Starlette/FastAPI versions, which is important for browser audio seeking.
- Session queues are lazily created on first download rather than on `/session`.
- The global `songs/` pool prevents repeat downloads across sessions, while per-session ownership is tracked separately in memory.
- For production hardening, validate all externally supplied identifiers before using them in filesystem paths.
