# Tech Stack — local-media-downloader

> Se completa la primera vez durante el bootstrap (ver BOOTSTRAP.md),
> leyendo ARCHITECTURE.md/TECHNICAL_SPEC.md UNA vez. Después de eso, este
> archivo se actualiza SOLO si un cambio de stack/arquitectura es inamovible
> (ver PROTOCOLO_SALIDA.md §1) — no en cada sesión.

## Stack Actual

**Lenguaje:** Python 3.12+ (backend), TypeScript (frontend/extension)

**Dependencias principales:**
- Backend: FastAPI, Granian, Pydantic, SQLite (stdlib, WAL), yt-dlp + yt-dlp-ejs 0.8 (JS challenge solvers, corre sobre Deno) + Deno (runtime JS interno del extractor), curl-cffi 0.16 (TLS impersonation: sitios como TikTok rechazan el TLS de Python vanilla), FFmpeg/FFprobe (binarios externos)

**Resolución de binarios (no depender del PATH global):**
- `yt-dlp` 2026.8.19 es dependencia **Python** del uv env; se invoca siempre como `[sys.executable, "-m", "yt_dlp", ...]`, jamás como `yt-dlp` del PATH.
- **Deno 2.9.6 vía pnpm** (devDependency raíz + `allowBuilds: { deno: true }` en `pnpm-workspace.yaml`, porque su binario se descarga en postinstall y pnpm 11 bloquea build scripts por defecto; `onlyBuiltDependencies` ya no existe en pnpm 11 → Ref. 10.3). Se le pasa a yt-dlp con `--js-runtimes deno:<path>`.
- Orden de búsqueda en `adapters/tool_paths.py`: override explícito → `bin/` del bundle frozen (PyInstaller onedir, Fase 16; vacío en desarrollo) → `node_modules/.bin` del workspace → venv del uv → PATH. La MISMA función resuelve en runtime y en Diagnostics (`detect_tools` compone argv con `yt_dlp_argv()`/`find_deno()`/`ffmpeg_argv()`/`ffprobe_argv()`); un detector que resuelva por su cuenta reporta una máquina que no existe (Ref: 17.6). `web_dist` es frozen-aware (`config.default_web_dist`, `LMD_WEB_DIST` overridea).
- FFmpeg/FFprobe: `LMD_FFMPEG` > venv del uv > PATH.
- Frontend: Svelte 5, Vite, TypeScript, Tailwind CSS v4 (`@theme` en `apps/web/src/app.css`), pnpm, **Archivo** (web font self-hosted en `apps/web/public/fonts/`, subsets latin/latin-ext, SIL OFL 1.1 — sin CDN: el dashboard se ve igual offline)
- Extension: TypeScript, Manifest V3, Vite
- Monorepo: uv + `.venv` + `uv.lock` (Python), pnpm (TS, único package manager JS)

**Arquitectura:**
```text
local-media-downloader/
├── apps/
│   ├── api/        # FastAPI + Granian (src/, tests/, pyproject.toml)
│   ├── web/        # Svelte 5 + Vite + Tailwind (assets estáticos servidos por FastAPI)
│   └── extension/  # TS MV3, Vite, browser/ chrome|firefox adapter
├── packages/
│   └── contracts/
├── docs/
├── data/           # app.db, jobs/<job-id>/{source,work,output,logs}, cache/, logs/
├── pyproject.toml
├── uv.lock
├── pnpm-workspace.yaml
└── README.md
```
Monolito modular local-first con scheduler durable de jobs (asyncio, sin Celery/RQ/Redis). API no contiene lógica yt-dlp/FFmpeg; workers ejecutan subprocesos aislados; SQLite solo metadata/estado (nunca bytes de media). Progreso en tiempo real vía SSE (`GET /api/v1/events`); acciones del usuario vía HTTP. En producción FastAPI sirve el build estático de Svelte — sin servidor Node en runtime.

**Configuración tooling:** uv (env/deps), pytest + httpx (Pyright para types, Ruff lint+format), Vite (frontend/extension); ESLint 10 + typescript-eslint + eslint-plugin-svelte, Prettier 3 (svelte + tailwind plugins), Vitest 5 (tests JS: extensión + web con jsdom + @testing-library/svelte; Zod solo como devDependency de tests de contrato), `pre-commit` 4 (hooks ruff+prettier); no mypy (Pyright único por decisión 20, ver `docs/TESTING.md` §5), no watchfiles en runtime. CI = GitHub Actions con matriz `ubuntu-latest` + `windows-latest`.

**Checks (paridad con CI):** `uv run ruff check . && uv run ruff format --check .`, `uv run pyright`, `uv run pytest` (`-m "not smoke"` para la suite rápida), `pnpm lint`, `pnpm format:check`, `pnpm check`, `pnpm test`, `pnpm build`. Playbook completo + política STOP para modelos baratos: `docs/TESTING.md`.

**Packaging:** Windows primero — PyInstaller onedir → Inno Setup. Binarios third-party bundled y pineados (FFmpeg LGPL preferible); el entrypoint frozen (`lmd_entry.py`) llama `multiprocessing.freeze_support()` antes que nada porque Granian spawnea su worker por multiprocessing (Ref: 17.10), sirve `exe -m yt_dlp` por runpy con los extractores colectados a mano (Ref: 17.13) y el data dir frozen defaultea a `%APPDATA%`. THIRD_PARTY_NOTICES.md; licencia del proyecto Apache-2.0.

**Suite de tests:** 705 (563 pytest en `apps/api` — 562 fast (incluye 3 live opt-in con `LMD_LIVE_NETWORK=1` que skip por default) + 1 smoke `-m smoke` con servidor real — + 116 Vitest en `apps/web` + 26 Vitest en `apps/extension`)

---

## Protocolos Críticos (Inamovibles)

> Protocolos Críticos solo para invariantes que costó aprender — no transcribir
> el spec. Regla corta y prescriptiva acá. La historia completa (bug, root
> cause, código) vive en `lessons_learned.md` o `lessons_learned_archive.md` —
> referenciada por número `(Ref: X.Y)`, nunca repetida palabra por palabra.

1. Un miembro del workspace uv sólo queda instalado con `uv sync` si el root lo declara en `dependencies` + `[tool.uv.sources] { workspace = true }`. (Ref: 1.1)
2. `apps/web` y `apps/extension` se compilan a assets estáticos; el manifest MV3 y el `index.html` del popup se copian a `dist/` con paths fijos (`src/background/index.js`, `src/popup/index.html`) que el manifest referencia literalmente.
3. `uv.lock` y `pnpm-lock.yaml` se versionan; CI usa `uv sync --locked` y `pnpm install --frozen-lockfile`. Ningún lockfile puede quedar ignorado. (Ref: 1.2)
4. `.gitignore` ignora `.claude/`, `.opencode/` y `graphify-out/` (config de agente con rutas absolutas de la máquina y artefactos generados). `.agent/memory/` sí se versiona.
5. Todo archivo nuevo o editado debe pasar por su formateador (`uv run ruff format`, `pnpm exec prettier --write`) ANTES de commitear: el hook `pre-commit` lo exige y CI lo revalida. (Ref: 1.3)
6. Base de datos: `data/app.db` en WAL + `foreign_keys=ON` + `synchronous=NORMAL`, `isolation_level=None` con transacciones `BEGIN IMMEDIATE` explícitas, migraciones append-only versionadas con `PRAGMA user_version`. Conexión única en `app.state.db` creada en el lifespan y cerrada al shutdown. `jobs.state` es la única fuente de verdad; `job_events` es audit sin URLs completas (solo `source_url_hash`).
7. Capas: `domain/` (modelos, `ErrorCode`, puertos, política de URLs) no importa nunca yt-dlp ni FastAPI; `adapters/` es el único lugar que conoce herramientas externas; `services/` orquesta; `app.py` sólo valida y delega. La validación de URL se aplica en el **service**, no en el adapter, para que ninguna implementación del puerto pueda saltársela.
8. `quality_score` ordena candidatos para el planner pero jamás declara más calidad de la que tiene la fuente: la resolución domina y "combined" sólo desempata (un 360p muxed no puede ganarle a un 1080p video-only).
9. `list_jobs` pagina por cursor (keyset) sobre `(priority DESC, created_at DESC, id DESC)`; nunca `OFFSET`. El `id` al final es obligatorio: `created_at` tiene resolución de milisegundos y sin desempate único el cursor salta o duplica filas. Índice `idx_jobs_sort` (migración v2) elimina el TEMP B-TREE: página superficial 26.10 ms → 0.18 ms a cambio de +8% en escrituras. `MAX_PAGE_SIZE=500`. Todas las respuestas de API llevan `Cache-Control: no-store` (loopback, estado en vivo, sin CDN).
10. La UI web vive bajo el MISMO origen loopback: FastAPI sirve `apps/web/dist` en `/` (`_mount_web_ui`: estáticos en `/assets` + fallback SPA); la `/` nunca es JSON — el banner del servicio está en `GET /api/v1`. Una ruta `/api/*` desconocida siempre responde 404 JSON estructurado, jamás el shell HTML (los clientes parsearían HTML como JSON). (Ref: 8.2)
11. Contrato de handoff browser→local: la extensión abre `<service>/?url=<encodeURIComponent(mediaUrl)>` y la SPA lee ese parámetro al arrancar para prellenar Resolve (sin router). La extensión **solo** habla con loopback: `host_permissions` = `http://127.0.0.1/*` + `http://localhost/*` (nunca `<all_urls>`), validado en `normalizeServiceUrl` y fijado por test; el probe de salud tiene timeout propio y nunca cuelga el popup. (Ref: 9.1)
12. Frontera de seguridad (Fase 10, todo en `security.py` + middleware `security_boundary`): (a) bind refused si el host no es loopback; (b) `Host` y `Origin` deben ser loopback (anti DNS-rebinding; `Origin: null` se rechaza); (c) token de instalación en la tabla `settings`, comparado con `secrets.compare_digest`, obligatorio en todo `/api/*` salvo `/api/v1` y `/api/v1/health`; llega al dashboard por `<meta name="lmd-token">` + cookie `HttpOnly`/`SameSite=Strict` inyectados en el shell, y el SSE se autentica con la cookie porque EventSource no manda headers; (d) nunca se loguea el token (`register_secret` + redacción). Fuentes loopback/privadas/metadata se rechazan con `BLOCKED_SOURCE` (guarda SSRF) y credenciales embebidas en la URL también. (Ref: 10.1, 10.2)
13. Ciclo de vida de datos (Fase 12): (a) el output final vive en `output_root` (config de operador, `LMD_OUTPUT_ROOT`, nunca seteable por API) bajo una regla cerrada (`flat`/`by_extractor`/`by_date`); el job dir solo guarda temporales que retention puede borrar; (b) duplicado = misma URL normalizada + mismo intent + job no-terminal (columna `dedupe_key` indexada; COMPLETED/FAILED/CANCELLED no cuentan); (c) retention mide edad por `updated_at` y el mantenimiento nunca lo toca — redactar/borrar no es una transición (Ref: 12.1); (d) retry manual resetea `attempt_count` y errores, y vale desde FAILED/CANCELLED/RECOVERY_REQUIRED.
14. El progreso en vivo se parsea de la salida de yt-dlp con `--progress-template` + `RECORD_PREFIX` (`lmd` + `\x1f`); el template NO lleva el prefijo de tipo `download:` porque la herramienta lo consume, y su contrato se testea renderizando con `parse_options`/`evaluate_outtmpl` de yt-dlp, nunca armando la línea a mano. (Ref: 17.5)
15. `yt-dlp-ejs` es dependencia declarada y se detecte por import (`version`, no `__version__`): sin él (o sin Deno) se pierden formatos de los sitios con JS challenge, y el bundle lo recoge con `collect_all` en `lmd.spec`. `THIRD_PARTY_NOTICES.md` declara licencias desde el `License-Expression` del metadata instalado (yt-dlp es Unlicense, no GPL).
16. El sistema de diseño es normativo desde `DESIGN.md` (raíz, + `.impeccable/design.json`): tokens `@theme` en `apps/web/src/app.css` (ground/panel/raised/well/seam/ink/accent + lámparas ok/warn/crit), `.fig` (tabular-nums) para todo número en movimiento, íconos propios en `src/lib/icons/` (currentColor, sin librería), marca bolt recolor sky (`Mark.svelte` + favicon). `PRODUCT.md` (raíz) es la verdad de producto que lo alimenta. La extensión usa los mismos tokens: popup con hex literales de `DESIGN.md` (sin Tailwind), íconos MV3 en `public/icons/` con test de contrato contra el manifest.
17. Los assets del web UI que viven en el dist root (`favicon.svg`, `fonts/*.woff2`) se sirven como archivos reales con content-type explícito desde `web_index` — nunca el shell. `index.html` es la única excepción: siempre pasa por la vía que inyecta el token. (Ref: 17.8)
18. La extensión se empaqueta multiplataforma con `web-ext` (devDependency de `@lmd/extension`: lint + build POSIX + sign AMO `unlisted` condicional a secrets); jamás `Compress-Archive` en Windows (entradas con `\` que Firefox no resuelve). El release valida los nombres crudos del directorio central (`packaging/validate_extension.py`) antes del staging plano. FFmpeg en CI/release se resuelve por la API de BtbN sin nombres hardcodeados. (Ref: 17.15, 17.16)
19. Arranque por consola: sin `--verbose` el proceso principal imprime el banner Braille (`banner.BANNER_ART`, máx. 76 cols) y corre en WARNING (Granian + API; el nivel se propaga al worker vía `LMD_LOG_LEVEL` porque `create_app` reconstruye settings desde env); `--verbose` o un `LMD_LOG_LEVEL` explícito conservan el nivel configurado. stdout/stderr se reconfiguran a UTF-8 y los prints de arranque llevan flush. (Ref: 17.17)
