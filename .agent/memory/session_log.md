# Session Log — local-media-downloader

> MEMORIA ACTIVA. Se lee completa al inicio de sesión.
> REGLA DE ROTACIÓN (obligatoria, no opcional): al cerrar CADA sesión nueva,
> la sesión que hoy está en "ÚLTIMA SESIÓN" se comprime a 1-3 líneas y pasa a
> "HISTORIAL RELEVANTE"; el detalle completo se mueve a `session_log_archive.md`.
> Nunca debe haber más de 1 sesión en detalle completo en este archivo.
> Si este archivo supera ~150-200 líneas, la compresión no se está
> aplicando — parar y corregir antes de seguir agregando.

---

## ÚLTIMA SESIÓN (detalle completo)

`Sesión 39 — 2026-12-12 — Muse Ember 1.1 Free vía OpenCode (PowerShell/Windows)`

- **Extensión Firefox rota en v0.1.2 (reporte del usuario en LibreWolf):** manifiesto solo-`service_worker` sin Gecko ID + ZIP de `Compress-Archive` con entradas `\` que Firefox no resuelve. Fix Modalidad A: manifiesto único `scripts`+`service_worker` (patrón MDN), ID `local-media-downloader@chommclitos.dev`, `data_collection_permissions.browsingActivity` anidado (sin `strict_min_version`), `web-ext` 10.9.0 devDep (lint 0 errores/1 warning esperado) + validador de directorio central crudo (`packaging/validate_extension.py`, 9 tests) + firma AMO `unlisted` condicional a secrets en `release.yml`. AMO aprobó 0.1.3 y la XPI firmada se instaló OK (usuario). Commit `2cf58f6`. **Regla 17.15.**
- **FFmpeg 404 por dónde mires:** BtbN dropeó el asset `n9.0` de su rolling `latest` → 404 en release y después en CI. Resolución por API en ambos workflows y OS (master-latest preferido, fallback mayor `n*`; ubuntu descubre el `bin/` extraído). Commits `db4b016` (release) y `7c2fa1a` (CI + bump 0.1.4, para no duplicar la versión AMO ya registrada por el dispatch). **Regla 17.16.**
- **v0.1.4 publicado:** CI verde en main → tag anotado `v0.1.4` en `7c2fa1a` → Release run `48929353370` success, verificado con `gh`: instalador + zip Chromium + **XPI firmada 0.1.4** + SHA256SUMS. Gates de la sesión: pytest 580, Vitest 121+28, ruff/pyright/eslint/tsc verdes.
- **README reescrito para lector nuevo** (commiteado en `68d9949`): ruta instalador primero, extensión Chromium vs Firefox separadas con pasos de instalación/actualización, uso diario, privacidad, fuente/dev al final. Queda señalado que falta el archivo `LICENSE` en raíz (la Apache-2.0 consta en `THIRD_PARTY_NOTICES.md`).
- **Banner Braille de arranque (tarea posterior al protocolo):** arte Unicode (U+2800–U+28FF) desde foto de leopardo de las nieves —recorte al sujeto, 52 cols con compensación 2×4, gamma + Floyd–Steinberg para terminal oscura— como constante `BANNER_ART` en `banner.py` (imagen y generador temporarios borrados). Arranque normal (sin `--verbose`, flag nuevo): INFO silenciado en Granian y API (nivel propagado al worker vía entorno porque `create_app` reconstruye settings desde env), stdout/stderr a UTF-8 seguro, banner + líneas de estado con flush. Verificado en runtime en ambos modos (health real; `--verbose` conserva logs completos) y confirmado visualmente por el usuario desde `Start-LMD.bat`. Publicado en **v0.1.5** (commit `68d9949`, tag `v0.1.5`, Release verificado con `gh`: instalador con banner + XPI firmada 0.1.5).

---

## HISTORIAL RELEVANTE (comprimido, detalle completo en session_log_archive.md)

- `Sesión 38 — 2026-10-10` — Job COMPLETED mostraba error rancio (`SOURCE_UNAVAILABLE` de un intento previo): `transition()` solo seteaba errores vía COALESCE, nunca los limpiaba; fix `CASE WHEN COMPLETED THEN NULL` + tests, **v0.1.2 publicado** (Regla 17.14).

- `Sesión 37 — 2026-10-10` — Reporte app instalada: probes/descargas frozen booteaban servidores anidados (Offline + check lento) → dispatch `-m` por runpy + extractores en el spec (1752/1752 = dev, cold /health 2.2 s) + v0.1.1 publicado (Regla 17.13).

- `Sesión 36 — 2026-10-10` — Pipeline de Release (workflow en tags: bundle+smoke+Inno+zip→GitHub Release) + fix `freeze_support` (Regla 17.10, reserva smoke Fase 16 cerrada) + publicación v0.1.0 tras 3 runs rojos (Reglas 17.11/17.12) con instalador ~145 MB.

- `Sesión 35 — 2026-10-10` — Fix fantasma post-completed (ingest ignora scheduler, JobDetails revalida + resync 409, 121 Vitest) + launcher doble clic Start-LMD.bat/.ps1 verificado con boot real + README daily use.

- `Sesión 34 — 2026-10-08` — Rediseño visual completo + branding app y extensión (DESIGN.md normativo, Archivo self-hosted, íconos propios, stage rail con staleness, fix SSE en History + serving dist-root, Reglas 17.8/17.9). 705 tests.

- `Sesión 33 — 2026-10-08` — Progreso en vivo (17.5) + Diagnostics resuelve binarios como el adapter (17.6) + `yt-dlp-ejs` como dependencia real; push con fix CI/Deno (17.7). 675 tests.

- `Sesión 32 — 2026-10-08` — TikTok con curl-cffi (impersonation) + `workers_kill_timeout=1` (Ctrl+C hang); README user-facing; commit `2f251ca`.

- `Sesión 31 — 2026-10-08` — Probe del popup a 6 s (cache-miss lento de health: 4 subprocess secuenciales); frontend verde.
- `Sesión 30 — 2026-10-08` — Popup Offline intermitente (cache-miss vs timeout): retry ante throw + detalle preservado; 3 tests; frontend verde.
- `Sesión 29 — 2026-10-08` — Saga sticker-webp interop (ANMF sub-frames vs decoder ≤8.x) + CI 4/4 con BtbN 9.0 en ambos OS; 657 tests, Regla 17.3.
- `Sesión 28 — 2026-10-08` — FFmpeg en CI ubuntu + fix 403 dev (`changeOrigin: true`, Regla 17.2); frontend verde.
- `Sesión 27 — 2026-10-08` — Trial browser (servidor WMI desacoplado, health+shell OK) + CI ubuntu en verde (glibc vs Winsock, Regla 17.1); 655 tests.
- `Sesión 26 — 2026-10-08` — Revisión HANDOFF + cierre Fase 17: test cancel-running endurecido (CANCELLED estricto + no-orphans); gates verdes, 653 tests.
- `Sesión 25 — 2026-10-08` — Cierre Fase 16 con 2 reservas de hardware (smoke bundle + browser real, en observations.md); sin código; gates dev verdes Sesión 24.
- `Sesión 24 — 2026-10-08` — Revisión HANDOFF Fase 16: spec portable, web_dist/bin frozen-aware, entry shim, staging script; bundle compila 2× pero smoke colgado → Fase 16 abierta; 652 tests verdes.
- `Sesión 23 — 2026-10-08` — Verificación HANDOFF + cierre real Fase 15 (re-medición hermética: boot 0.56–1.64 s, árbol ~82 MB WS; 22.5 MB refutado); 645 tests; gates verdes.
- `Sesión 22 — 2026-10-08` — Cierre Fase 15 declarado (startup ~10.3 s, WS ~22.5 MB, gates verdes); Sesión 23 lo auditó: memoria era un solo proceso y faltaban 8/9 bullets → re-medido y corregido.
- `Sesión 21 — 2026-10-08` — Verificación HANDOFF + cierre Fase 14 advanced processing; 645 tests; gates verdes.
- `Sesión 20 — 2026-10-07` — Auditoría+fix slice audio normalization Fase 14 (loudnorm forzaba transcode, rechazos remove/presets, `_supports_audio_normalize` por firma, stub legacy restaurado); Regla 14.2; 629 tests.

- `Sesión 19 — 2026-10-07` — Slice audio normalization Fase 14 (loudnorm I=-14/LRA=11/TP=-1.5 en intent→planner→executor→ffmpeg); verificado y corregido en Sesión 20.
- `Sesión 18 — 2026-10-07` — Fix encode-options Fase 14 + verificación; pyright 0, 491 tests; pendientes subtítulos, metadata, audio normalization.
- `Sesión 17 — 2026-10-07` — Slice crop Fase 14 (fix `_crop_filter` `w:h[:x:y]` + check de caja exacto solo sin resize; one-pass observable); 545 tests; commit + push.
- `Sesión 16 — 2026-10-07` — Slice resize Fase 14 (fix `parse_resize` con cotas + rechazos planner + bbox single-pass trim+resize); 501 tests; commit + push.
- `Sesión 15 — 2026-10-07` — Slice trim Fase 14 (fix `_run`/`_check_trimmed` unlink + validate pura); 469 tests; commit + push.

- `Sesión 13 — 2026-10-07` — Sistema de gates para modelos baratos (`docs/TESTING.md`, contratos backend, suite web 85 Vitest, smoke e2e); 415 tests.
- `Sesión 12 — 2026-10-07` — Fase 12 (Batch + history + retention + output root + notificaciones); Reglas 12.1, 12.2.
- `Sesión 11 — 2026-10-06` — Cierre/verificación: fix pnpm 11 (`allowBuilds: { deno: true }`), CI 4/4 verde; Fase 11 evaluada (Native Messaging NO se implementa, se reevalúa en 16); sin browser real hasta Fase 16.
- `Sesión 10 — 2026-10-06` — Fase 10: token, Host/Origin, bind loopback, SSRF guard, sanitización de filenames, rate limit; Reglas 10.1, 10.2, 10.3.
- `Sesión 9 — 2026-10-06` — Fase 9: extensión MV3, handoff `?url=`, health Connected/Offline; Regla 9.1.
- `Sesión 5 — 2026-10-06` — Fases 4 (FFmpeg/FFprobe adapters) + 5 (execution planner). 163 tests.
- `Sesión 4 — 2026-10-04` — Fase 3 yt-dlp adapter; quality_score reescrito;
  Deno 2.9.6 vía pnpm; auditoría SQL (cursor keyset + idx_jobs_sort). 141 tests.
- `Sesión 3 — 2026-10-04` — Fase 2: SQLite + job state machine.
- `Sesión 2 — 2026-10-04` — Fase 1: skeleton FastAPI+Granian.
- `Sesión 1 — 2026-10-04` — Fase 0: monorepo uv+pnpm.
