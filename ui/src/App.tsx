import {
  Download,
  Loader2,
  Music2,
  Play,
  RefreshCw,
  Sparkles,
  SkipBack,
  SkipForward,
  Trash2,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useRef, useState } from "react";

type StatusTone = "idle" | "ok" | "warn" | "error";

type ApiStatus = {
  message: string;
  tone: StatusTone;
};

type DownloadResponse = {
  status?: {
    successful?: string[];
    failed?: string[];
  };
};

type SongMetadata = [string, string, string];

type QueueSong = {
  song_path: string;
  metadata: SongMetadata;
};

type QueueSongResponse = QueueSong | string;

type CurrentSongResponse = {
  current_song: QueueSongResponse;
};

const initialApiBase = localStorage.getItem("apiBase") || "http://127.0.0.1:8000";
const unknownMetadata: SongMetadata = ["Unknown Title", "Unknown Artist", "Unknown Album"];

function normalizeApiBase(value: string) {
  return (value.trim() || "http://127.0.0.1:8000").replace(/\/$/, "");
}

function parseUrls(value: string) {
  return value
    .split(/\n|,/)
    .map((url) => url.trim())
    .filter(Boolean);
}

function isSupportedVideoUrl(value: string) {
  try {
    const url = new URL(value);
    return url.protocol === "http:" || url.protocol === "https:";
  } catch {
    return false;
  }
}

function displaySongName(songPath: string) {
  return songPath.split("/").filter(Boolean).pop() || songPath;
}

function videoIdFromSongPath(songPath: string) {
  const filename = displaySongName(songPath);
  return filename.endsWith(".mp3") ? filename.slice(0, -4) : filename;
}

function normalizeSong(song: QueueSongResponse): QueueSong {
  if (typeof song === "string") {
    return {
      song_path: song,
      metadata: unknownMetadata,
    };
  }

  return {
    song_path: song.song_path,
    metadata: Array.isArray(song.metadata) ? song.metadata : unknownMetadata,
  };
}

function songTitle(song: QueueSong) {
  const title = song.metadata[0];
  return title && title !== "Unknown Title" ? title : displaySongName(song.song_path);
}

function songArtistAlbum(song: QueueSong) {
  const artist = song.metadata[1] || "Unknown Artist";
  const album = song.metadata[2] || "Unknown Album";
  return album === "Unknown Album" ? artist : `${artist} - ${album}`;
}

export default function App() {
  const [apiBase, setApiBase] = useState(initialApiBase);
  const [sessionId, setSessionId] = useState(localStorage.getItem("sessionId") || "");
  const [queueStarted, setQueueStarted] = useState(false);
  const [queue, setQueue] = useState<QueueSong[]>([]);
  const [currentSong, setCurrentSong] = useState<QueueSong | null>(null);
  const [urlText, setUrlText] = useState("");
  const [busy, setBusy] = useState(false);
  const [connected, setConnected] = useState(Boolean(localStorage.getItem("sessionId")));
  const [status, setStatus] = useState<ApiStatus>({
    message: sessionId
      ? "Saved session loaded. Paste links to download and queue songs."
      : "Starting a listening session...",
    tone: sessionId ? "warn" : "idle",
  });
  const audioRef = useRef<HTMLAudioElement>(null);
  const sessionStartedRef = useRef(false);

  const base = useMemo(() => normalizeApiBase(apiBase), [apiBase]);
  const canUseApi = connected && Boolean(sessionId);
  const currentSongName = currentSong ? songTitle(currentSong) : "Nothing selected";
  const currentSongDetail = currentSong ? songArtistAlbum(currentSong) : "No song selected";

  function apiUrl(path: string, params: Record<string, string> = {}) {
    const url = new URL(path, base);
    Object.entries(params).forEach(([key, value]) => {
      if (value) {
        url.searchParams.set(key, value);
      }
    });
    return url;
  }

  async function requestJson<T>(path: string, options: RequestInit & { params?: Record<string, string> } = {}) {
    const response = await fetch(apiUrl(path, options.params), {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    });

    if (!response.ok) {
      let detail = response.statusText;
      try {
        const payload = await response.json();
        detail = payload.detail || detail;
      } catch {
        detail = await response.text();
      }
      throw new Error(detail || `Request failed with ${response.status}`);
    }

    return response.json() as Promise<T>;
  }

  function streamUrl(song: QueueSong) {
    return apiUrl(`/audio/stream/${encodeURIComponent(videoIdFromSongPath(song.song_path))}`, {
      session_id: sessionId,
    }).toString();
  }

  function selectSong(song: QueueSongResponse) {
    const normalizedSong = normalizeSong(song);
    setCurrentSong(normalizedSong);
    if (audioRef.current) {
      audioRef.current.src = streamUrl(normalizedSong);
      audioRef.current.load();
    }
  }

  function clearCurrentSong() {
    setCurrentSong(null);
    if (audioRef.current) {
      audioRef.current.removeAttribute("src");
      audioRef.current.load();
    }
  }

  async function startSession() {
    setBusy(true);
    setStatus({ message: "Starting a listening session...", tone: "warn" });

    try {
      const payload = await requestJson<{ session_id: string }>("/session");
      setSessionId(payload.session_id);
      setConnected(true);
      setQueueStarted(false);
      setQueue([]);
      clearCurrentSong();
      localStorage.setItem("apiBase", base);
      localStorage.setItem("sessionId", payload.session_id);
      setStatus({
        message: "Paste links one per line to create your queue.",
        tone: "ok",
      });
    } catch (error) {
      setConnected(false);
      setSessionId("");
      localStorage.removeItem("sessionId");
      setStatus({
        message: `Could not start the session: ${error instanceof Error ? error.message : "Unknown error"}`,
        tone: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (sessionStartedRef.current || sessionId) {
      return;
    }

    sessionStartedRef.current = true;
    void startSession();
  }, [sessionId]);

  async function refreshQueue(quiet = false) {
    if (!canUseApi) {
      return;
    }

    if (!queueStarted) {
      setQueue([]);
      if (!quiet) {
        setStatus({ message: "Paste links and load tracks to create your queue.", tone: "idle" });
      }
      return;
    }

    if (!quiet) {
      setStatus({ message: "Refreshing queue...", tone: "warn" });
    }

    try {
      const payload = await requestJson<QueueSongResponse[]>("/music/queue/", {
        params: { session_id: sessionId },
      });
      setQueue(Array.isArray(payload) ? payload.map(normalizeSong) : []);
      if (!quiet) {
        setStatus({
          message: `${payload.length} song${payload.length === 1 ? "" : "s"} in queue.`,
          tone: "ok",
        });
      }
    } catch (error) {
      setQueue([]);
      setStatus({
        message: `Could not load queue: ${error instanceof Error ? error.message : "Unknown error"}`,
        tone: "error",
      });
    }
  }

  async function downloadUrls(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!canUseApi) {
      setStatus({ message: "Session is still starting. Try again in a moment.", tone: "warn" });
      return;
    }

    const submittedUrls = parseUrls(urlText);
    const validUrls = submittedUrls.filter(isSupportedVideoUrl);

    if (submittedUrls.length === 0) {
      setStatus({ message: "Paste at least one supported link.", tone: "warn" });
      return;
    }

    if (validUrls.length === 0) {
      setStatus({ message: "No supported links found.", tone: "warn" });
      return;
    }

    setBusy(true);
    setStatus({ message: "Downloading tracks. This can take a while.", tone: "warn" });

    try {
      const payload = await requestJson<DownloadResponse>("/audio/download", {
        method: "POST",
        params: { session_id: sessionId },
        body: JSON.stringify({ urls: validUrls }),
      });
      const successful = payload.status?.successful?.length || 0;
      const failed = payload.status?.failed?.length || 0;
      const filtered = submittedUrls.length - validUrls.length;
      setUrlText("");
      setQueueStarted(true);
      const nextQueue = await requestJson<QueueSongResponse[]>("/music/queue/", {
        params: { session_id: sessionId },
      });
      setQueue(nextQueue.map(normalizeSong));
      setStatus({
        message: `${successful} downloaded and queued. ${failed} failed.${filtered ? ` ${filtered} invalid skipped.` : ""}`,
        tone: failed || filtered ? "warn" : "ok",
      });
    } catch (error) {
      setStatus({
        message: `Download failed: ${error instanceof Error ? error.message : "Unknown error"}`,
        tone: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  async function moveQueue(direction: "next" | "prev") {
    if (!canUseApi) {
      setStatus({ message: "Session is still starting. Try again in a moment.", tone: "warn" });
      return;
    }

    setBusy(true);
    try {
      const payload = await requestJson<CurrentSongResponse>(`/music/queue/${direction}`, {
        method: "POST",
        params: { session_id: sessionId },
      });
      selectSong(payload.current_song);
      setStatus({ message: `Moved to ${songTitle(normalizeSong(payload.current_song))}.`, tone: "ok" });
      await refreshQueue(true);
    } catch (error) {
      setStatus({
        message: `Could not move queue: ${error instanceof Error ? error.message : "Unknown error"}`,
        tone: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  async function playQueuedSong(song: QueueSong) {
    if (!canUseApi) {
      setStatus({ message: "Session is still starting. Try again in a moment.", tone: "warn" });
      return;
    }

    setBusy(true);
    try {
      const payload = await requestJson<CurrentSongResponse>("/music/queue/play", {
        method: "POST",
        params: {
          session_id: sessionId,
          song_path: song.song_path,
        },
      });
      selectSong(payload.current_song);
      setStatus({ message: `Playing ${songTitle(normalizeSong(payload.current_song))}.`, tone: "ok" });
    } catch (error) {
      setStatus({
        message: `Could not play song: ${error instanceof Error ? error.message : "Unknown error"}`,
        tone: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  async function removeSong(song: QueueSong) {
    setBusy(true);
    try {
      await requestJson<{ message: string }>(`/music/queue/remove/${encodeURI(song.song_path)}`, {
        method: "DELETE",
        params: { session_id: sessionId },
      });
      if (currentSong?.song_path === song.song_path) {
        clearCurrentSong();
      }
      const nextQueue = await requestJson<QueueSongResponse[]>("/music/queue/", {
        params: { session_id: sessionId },
      });
      setQueue(nextQueue.map(normalizeSong));
      setStatus({ message: `${songTitle(song)} removed from queue.`, tone: "ok" });
    } catch (error) {
      setStatus({
        message: `Could not remove song: ${error instanceof Error ? error.message : "Unknown error"}`,
        tone: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  async function exportSongs() {
    if (!canUseApi) {
      setStatus({ message: "Session is still starting. Try again in a moment.", tone: "warn" });
      return;
    }

    setBusy(true);
    setStatus({ message: "Preparing zip download...", tone: "warn" });

    try {
      const response = await fetch(apiUrl("/audio/export", { session_id: sessionId }));
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || "Export failed");
      }

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "songs.zip";
      document.body.append(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      setStatus({ message: "Zip download started.", tone: "ok" });
    } catch (error) {
      setStatus({
        message: `Could not export songs: ${error instanceof Error ? error.message : "Unknown error"}`,
        tone: "error",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="game-shell">
      <div className="scanlines" aria-hidden="true" />

      <header className="hud">
        <div className="hud__stats" aria-label="Session stats">
          <div className="hud-stat" data-state={connected ? "ok" : status.tone}>
            <span>Status</span>
            <strong>{connected ? "Ready" : "Starting"}</strong>
          </div>
          <div className="hud-stat">
            <span>Tracks</span>
            <strong>{queue.length}</strong>
          </div>
          <div className="hud-stat">
            <span>Mode</span>
            <strong>{currentSong ? "Live" : "Idle"}</strong>
          </div>
        </div>
      </header>

      <section className="arena-grid" aria-labelledby="page-title">
        <section className="input-panel">
          <h1 id="page-title">Paste music links</h1>
          <p className="input-copy">
            Add one URL per line. The tracks will appear in your queue when they are ready
            to play.
          </p>

          <form className="url-composer" onSubmit={downloadUrls}>
            <label htmlFor="url-input">Supported URLs, one per line</label>
            <textarea
              id="url-input"
              name="urls"
              rows={7}
              placeholder={"https://example.com/watch?v=...\nhttps://example.com/watch?v=...\nhttps://example.com/watch?v=..."}
              spellCheck={false}
              value={urlText}
              onChange={(event) => setUrlText(event.target.value)}
            />

            <div className="composer-actions">
              <button className="button button--primary" type="submit" disabled={busy || !canUseApi}>
                {busy ? <Loader2 className="spin" size={18} aria-hidden="true" /> : <Sparkles size={18} aria-hidden="true" />}
                Load tracks
              </button>
              <button
                className="button button--secondary"
                type="button"
                onClick={() => {
                  setUrlText("");
                  setStatus({ message: "Input cleared.", tone: "idle" });
                }}
              >
                <X size={18} aria-hidden="true" />
                Reset
              </button>
            </div>
          </form>

          <p className="status-bar" data-state={status.tone} role="status">
            {status.message}
          </p>
        </section>

        <div className="side-stack">
          <section className="player-core" aria-labelledby="player-title">
            <div className="panel-kicker">
              <Music2 size={18} aria-hidden="true" />
              Player
            </div>
            <h2 id="player-title">Now Playing</h2>

            <div className="core-display">
              <div className="track-orb" aria-hidden="true">
                <span />
              </div>
              <div className="track-meta">
                <p className="track-label">{currentSong ? "Current track" : "Waiting for track"}</p>
                <p className="track-title" id="current-song">
                  {currentSongName}
                </p>
                <p className="track-subtitle">{currentSongDetail}</p>
              </div>
            </div>

            <audio ref={audioRef} id="audio-player" controls preload="metadata" />

            <div className="player-actions">
              <button className="icon-button" type="button" disabled={busy || !canUseApi} onClick={() => moveQueue("prev")}>
                <SkipBack size={18} aria-hidden="true" />
                Prev
              </button>
              <button
                className="icon-button icon-button--primary"
                type="button"
                disabled={busy || !canUseApi}
                onClick={() => moveQueue("next")}
              >
                <SkipForward size={18} aria-hidden="true" />
                Next
              </button>
              <button className="button button--secondary" type="button" disabled={busy || !canUseApi} onClick={() => refreshQueue()}>
                <RefreshCw size={18} aria-hidden="true" />
                Refresh
              </button>
            </div>
          </section>

          <section className="roster-panel" aria-labelledby="queue-title">
            <div className="roster-panel__header">
              <div>
                <div className="panel-kicker">Downloaded Songs</div>
                <h2 id="queue-title">Queue</h2>
              </div>
              <button className="button button--primary" type="button" disabled={busy || !canUseApi || queue.length === 0} onClick={exportSongs}>
                <Download size={18} aria-hidden="true" />
                Download zip
              </button>
            </div>

            <ol className="queue-list" aria-live="polite">
              {queue.length === 0 ? (
                <li className="empty-state">
                  {canUseApi ? "No tracks loaded." : "Session booting."}
                </li>
              ) : (
                queue.map((song, index) => (
                  <li className="queue-item" key={song.song_path}>
                    <div className="queue-rank" aria-hidden="true">
                      {(index + 1).toString().padStart(2, "0")}
                    </div>
                    <div className="queue-item__meta" title={song.song_path}>
                      <span className="queue-item__title">{songTitle(song)}</span>
                      <span className="queue-item__subtitle">{songArtistAlbum(song)}</span>
                    </div>
                    <div className="queue-item__controls">
                      <button className="mini-button" type="button" disabled={busy || !canUseApi} onClick={() => playQueuedSong(song)}>
                        <Play size={16} aria-hidden="true" />
                        Play
                      </button>
                      <button className="mini-button mini-button--danger" type="button" onClick={() => removeSong(song)}>
                        <Trash2 size={16} aria-hidden="true" />
                        Remove
                      </button>
                    </div>
                  </li>
                ))
              )}
            </ol>
          </section>
        </div>
      </section>
    </main>
  );
}
