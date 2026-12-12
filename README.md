# Local Media Downloader

Download and transform media locally from almost any supported URL — YouTube,
TikTok, X/Twitter and every site supported by [yt-dlp](https://github.com/yt-dlp/yt-dlp).

A local-first modular monolith with a durable job scheduler: the service runs
entirely on your machine (loopback only, no telemetry, no accounts), the
dashboard is served by the same process, and a browser extension hands off
the page you are watching with one click.

## Highlights

- **Download** — best available quality by default, or pick container, codec,
  bitrate, framerate; presets for GIF, WebP, WhatsApp sticker and mobile.
- **Transform** — trim, resize, crop, audio normalization (loudnorm), audio
  extraction to MP3, stream copy when no re-encode is needed.
- **Reliable queue** — jobs persist in SQLite and survive crashes; live
  progress over SSE, cancel/retry, bounded retries with backoff.
- **Batch & history** — multi-URL submit, paginated history with manual retry,
  automatic retention (URLs redacted after 7 days, history kept 30 days).
- **Local security model** — binds to loopback only, per-installation token,
  strict Host/Origin checks, no secrets in logs.
- **Extension** — one click on any page sends its URL to the dashboard.

## Quick start — Windows (prebuilt installer)

This is the path for using the app without touching code or a terminal.
You need **nothing** preinstalled: the installer bundles Python, yt-dlp,
Deno, FFmpeg/FFprobe and the dashboard.

1. **Download the installer** from the
   [latest release](https://github.com/SantiagoSuarezL/local-media-downloader/releases/latest):
   `LocalMediaDownloader-<version>-win-x64.exe`. (Every asset in the release
   is listed with its SHA-256 in `SHA256SUMS.txt` if you want to verify the
   download.)
2. **Run it.** The binary is not commercially code-signed, so SmartScreen
   shows *Windows protected your PC*: click **More info → Run anyway**. This
   is expected for an independently published open-source binary — the same
   files are built from this public repository by GitHub Actions. Keep the
   desktop icon option checked.
3. **Start the app** by double-clicking the *Local Media Downloader* desktop
   icon. A console window opens and **that window is the service**: the API
   and the dashboard run in one process. Leave it open while you use the app;
   closing it (or `Ctrl+C`) stops the service, and the extension will then
   show **Offline**. To use the dashboard directly, open
   <http://127.0.0.1:8765/> in your browser.
4. **Install the browser extension** — the next section. Chromium and
   Firefox install extensions differently, so the steps differ.
5. **Use it** — see [Using the app](#using-the-app).

### Updating the installed app

Download the new release's installer and run it over the existing install.
Your settings, history and the app's data in
`%APPDATA%\Local Media Downloader` are preserved. Uninstalling (Windows
Settings → Apps) removes the app **and** that data folder.

## Browser extension

The extension is a small popup: it checks whether the local service is
reachable and, when you click *Open in Local Media Downloader*, opens the
dashboard with the current page's URL pre-filled in Resolve. It only ever
talks to `127.0.0.1`/`localhost`, its permission set is `activeTab` +
`storage` and nothing else, and the page URL leaves the browser only when
you click that button.

A release contains **two different artifacts**, because the browsers install
extensions differently:

### Chromium browsers — Chrome, Edge, Brave, Thorium

Download `LocalMediaDownloader-extension-<version>.zip` and:

1. Right-click it → *Extract All…* (any destination; keep the extracted
   folder — the unpacked extension loads from it).
2. Open your browser's extensions page — `chrome://extensions` (Edge:
   `edge://extensions`, Brave: `brave://extensions`) — and enable
   **Developer mode**.
3. Click **Load unpacked** and select the extracted folder that contains
   `manifest.json` (the folder itself, not the ZIP).
4. Pin the toolbar icon. The popup shows **Connected** while the service
   runs.

To update: download the new ZIP, extract it (over the old folder is fine),
then click the **Reload** button on the extension's card.

### Firefox and LibreWolf

Download `LocalMediaDownloader-extension-firefox-<version>.xpi` (a
Mozilla-signed add-on) and:

1. Open `about:addons` in Firefox (LibreWolf: same page).
2. Click the gear icon → **Install Add-on From File…** and select the `.xpi`
   (dragging the file onto the `about:addons` page works too).
3. Accept the permissions prompt. On Firefox 140+ it also describes the
   data the extension transmits: the current page URL, sent to your local
   service only when you click the popup button.
4. Pin the extension to the toolbar. It survives browser restarts like any
   normally installed add-on.

To update: download the new signed `.xpi` and install it from file again —
the stable add-on ID updates the existing install in place and keeps its
settings.

> **About `-unsigned.xpi` artifacts:** releases only ship one when Mozilla
> signing is not configured. Those are development builds: stock Firefox
> refuses unsigned add-ons permanently. LibreWolf can install them with
> `xpinstall.signatures.required=false`, and any Firefox can load one
> temporarily via `about:debugging` → *Load Temporary Add-on* (gone after a
> restart). End users should use the signed `.xpi`.

### Using the popup

- **Connected / Offline** shows whether <http://127.0.0.1:8765/> answers.
  If the service runs on a custom port, set its address in the popup's
  service field and save.
- **Open in Local Media Downloader** sends the active tab's URL; the manual
  URL field does the same for a pasted link. Both need a valid media URL
  and a connected service.

### Compatibility

| Browser family | Artifact | Verified |
|---|---|---|
| Chrome / Edge / Brave / Thorium | extension ZIP, loaded unpacked | Chrome-class verified (incl. Thorium); Edge/Brave use the identical mechanism |
| Firefox | signed `.xpi` | Verified with the 0.1.4 signed release |
| LibreWolf | signed `.xpi` | Verified |

## Using the app

### Downloading a video

1. **Resolve** — paste a URL (or use the extension) and resolve it to see
   title, duration and available formats.
2. **Create the job** — pick an intent (e.g. *best available video*, an audio
   MP3, or a preset) and submit. Adjust trim/resize/crop/codec options if you
   need them.
3. **Watch it run** — the Jobs view shows live progress, stage
   (download → process → validate → commit) and a cancel button while active.
4. **Collect the file** — finished media lands in
   `~/Downloads/Local Media Downloader/` by default. Organize it with
   `flat` / `by_extractor` / `by_date` output rules (Settings or
   `LMD_OUTPUT_RULE`).

### Starting and stopping

- **Installed app:** the desktop icon launches the service in its console
  window; close the window or press `Ctrl+C` to stop.
- **From source:** double-click `Start-LMD.bat` (see
  [Run from source](#run-from-source)) — it reuses an already-running
  service instead of starting a second copy.

## Privacy & security

- The service binds to **loopback only** (`127.0.0.1`); a non-loopback bind
  refuses to start. Nothing is exposed to your LAN or the internet.
- A per-installation token (created on first start, never logged) guards
  every API call; `Host`/`Origin` are validated on each request.
- No accounts, no telemetry, no cloud processing: downloads run on your
  machine, and the dashboard works fully offline.
- Retention is automatic: full source URLs are redacted after 7 days (a
  SHA-256 hash remains for dedupe), history is kept 30 days, and temporary
  job folders are cleaned after 24 hours (all tunable in
  [Configuration](#configuration)).

## Run from source

For developers, and for macOS/Linux (the prebuilt installer is Windows-only
for now).

### Requirements

- [uv](https://docs.astral.sh/uv/) (brings Python 3.12+ and every backend
  dependency: yt-dlp, curl-cffi — TLS impersonation some sites require — etc.)
- Node.js >= 22 with pnpm (builds the dashboard and the extension; also brings
  Deno, the JS runtime yt-dlp needs internally)
- FFmpeg + FFprobe on your `PATH` (or point `LMD_FFMPEG`/`LMD_FFPROBE` at them)

### First-time setup

```bash
uv sync          # Python environment + backend (editable)
pnpm install     # JS workspace: web, extension, shared contracts
pnpm build       # builds dashboard + extension into their dist/ folders
```

That is all: on first start the service creates its own `data/` directory
(SQLite database, job folders, logs) and a per-installation token. There is no
login screen — the token is handed to the dashboard automatically.

### Run

```bash
uv run --package local-media-downloader-api python -m local_media_downloader
```

Then open **http://127.0.0.1:8765/**. You should see the dashboard with a
green service status. `Ctrl+C` stops the service in about a second.

Or double-click **`Start-LMD.bat`** for daily use from a clone: it skips
starting a second copy if the service already answers, builds the dashboard
first if missing (`pnpm build`), starts the single service process and opens
the browser when ready. Keep that window open while you use it.

For the extension from source, load `apps/extension/dist` the same way as
above (unpacked in Chromium; in Firefox use *Load Temporary Add-on* →
`apps/extension/dist/manifest.json`).

## Where things live

| Path | Contents |
|---|---|
| `~/Downloads/Local Media Downloader/` | Final media files (override: `LMD_OUTPUT_ROOT`) |
| `./data/` (or `LMD_DATA_DIR`) | `app.db`, job temp folders, cache, logs — the installed app uses `%APPDATA%\Local Media Downloader` instead |
| `./apps/web/dist` | Dashboard build served by the API |

## Configuration

Every value is an environment variable prefixed with `LMD_`; the important ones:

| Variable | Default | Meaning |
|---|---|---|
| `LMD_PORT` | `8765` | Service port |
| `LMD_HOST` | `127.0.0.1` | Bind address (loopback only — non-loopback refuses to start) |
| `LMD_DATA_DIR` | `./data` | Database, job folders, logs |
| `LMD_OUTPUT_ROOT` | `~/Downloads/Local Media Downloader` | Where finished media goes |
| `LMD_OUTPUT_RULE` | `flat` | `flat` / `by_extractor` / `by_date` |
| `LMD_LOG_LEVEL` | `INFO` | Log level (WARNING quiets the console) |
| `LMD_SOURCE_URL_RETENTION` | `7days` | How long full URLs are kept |
| `LMD_HISTORY_RETENTION_DAYS` | `30` | History lifetime |
| `LMD_TEMPORARY_RETENTION_HOURS` | `24` | Temp folder cleanup |
| `LMD_SCHED_MAX_ACTIVE` / `_DOWNLOADS` / `_ENCODERS` | `3` / `2` / `1` | Concurrency budget |
| `LMD_FFMPEG` / `LMD_FFPROBE` | auto | Explicit paths to the binaries |

## Troubleshooting

| Symptom | Meaning / fix |
|---|---|
| Extension says **Offline** | Service not running (is the console window open?), or a different port — set the address in the popup's service settings. The first health check after startup can take a few seconds while tools are detected. |
| Extension icon/popup missing after installing from a release | Wrong artifact or folder: Chromium loads the **extracted folder containing `manifest.json`** (not the ZIP), Firefox installs the **`.xpi` file** (not the ZIP) via *Install Add-on From File…*. |
| Firefox rejects the `.xpi` as unsigned/corrupt | You downloaded an `-unsigned.xpi` on stock Firefox, which refuses unsigned add-ons. Use the signed `…-firefox-<version>.xpi`; unsigned builds are development-only (see the extension section). |
| `UNSUPPORTED_SOURCE` | The site or URL is not supported by the extractor. |
| `TOOL_OUTDATED` | The site changed and yt-dlp needs an update: `uv sync --upgrade-package yt-dlp` then restart. Installed from a release? Download the latest installer instead — it ships a current yt-dlp. |
| `SOURCE_UNAVAILABLE` | The video is gone, private, or the site refused this IP for that post — retry later or from another network. |
| `AUTH_REQUIRED` / `AGE_RESTRICTED` | Sign-in-only or age-gated media; not downloadable by design. |
| `GEO_RESTRICTED` | Not available from your location. |
| `DRM_PROTECTED` | DRM media can never be processed. |
| `NETWORK_ERROR` / `TIMEOUT` | Transient network problem — retry, the job keeps its place. |
| `INSUFFICIENT_DISK` | Less than 512 MB free for the working directory. |
| Port already in use | `LMD_PORT=8766` (the extension popup has a matching service-address field). |

## Development setup

Requires [uv](https://docs.astral.sh/uv/), Node.js >= 22 and pnpm.

```bash
uv sync                    # Python env + editable apps/api
pnpm install               # JS workspace (web, extension, contracts)
uv run pre-commit install # git hooks: ruff + prettier on every commit
```

### Working on the dashboard

Production serves the built dashboard from the API itself. For a hot-reload
dev loop instead:

```bash
pnpm dev   # Vite on http://127.0.0.1:5173, proxying /api to the service
```

Keep the service running on its own terminal; both share the same token
cookie, so logging in once at `:8765` covers `:5173` too.

## Checks

Run the same gates as CI before pushing:

```bash
uv run ruff check . && uv run ruff format --check .
uv run pyright && uv run pytest
pnpm lint && pnpm format:check && pnpm check && pnpm test && pnpm build
```

`docs/TESTING.md` is the gate playbook: exact order, what each suite covers,
and the mandatory stop-and-handoff policy when a gate is red.

## Layout

```text
apps/api            FastAPI + Granian service, job scheduler, execution adapters
apps/web            Svelte 5 + Vite + Tailwind dashboard (static assets)
apps/extension      Manifest V3 extension with a thin browser adapter
packages/contracts  Shared API contract types
docs/               Product and architecture specs
data/               Runtime data (git-ignored): app.db, jobs, cache, logs
```

`data/`, `dist/`, `.venv/`, `node_modules/`, `.claude/`, `.opencode/` and
`graphify-out/` are git-ignored. `uv.lock` and `pnpm-lock.yaml` are versioned.

## Documentation

- `docs/PRD.md` — product requirements
- `docs/ARCHITECTURE.md` — system design
- `docs/TECHNICAL_SPEC.md` — technical specification
- `docs/IMPLEMENTATION_PLAN.md` — phased implementation plan
- `docs/TESTING.md` — quality gates playbook
- `PRODUCT.md` — product truth and principles (drives the design tooling)
- `DESIGN.md` — visual system (normative tokens, named rules, components)
- `THIRD_PARTY_NOTICES.md` — bundled third-party components

## License

Local Media Downloader is licensed under the **Apache License 2.0**.
Bundled third-party components keep their own licenses — see
`THIRD_PARTY_NOTICES.md`.
