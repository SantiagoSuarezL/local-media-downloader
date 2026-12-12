# INDEX — Mapa de Memoria

> Leé esto SIEMPRE primero, completo (es corto a propósito).

## Estado del proyecto

**Proyecto:** local-media-downloader
**Fase actual:** 17 (cerrada en Sesión 32). Post-MVP: Sesiones 33-36 — progreso vivo/Diagnostics/`yt-dlp-ejs` (33), rediseño visual + `DESIGN.md` normativo (34), fix fantasma post-completed + launcher doble clic (35), pipeline de Release + **v0.1.0 publicado** (36, Reglas 17.10-17.12), fix frozen `-m yt_dlp` (probes+descargas en instalado) + **v0.1.1 publicado** (37, Regla 17.13), fix error rancio en COMPLETED + **v0.1.2 publicado** (38, Regla 17.14), extensión cross-browser con XPI firmada AMO + FFmpeg por API y **v0.1.4 publicado** (39, Reglas 17.15/17.16/17.17; README + banner Braille de arranque pendientes de commit)
**Próxima fase:** ninguna — MVP completo. La reserva del smoke del bundle quedó **cerrada** (Sesión 36: workflow Release verde en CI, Regla 17.10). La verificación de la extensión en browser quedó casi cerrada (Thorium/Chromium OK; Firefox OK con la XPI firmada 0.1.4 instalada — falta la observación directa SSE/cookie y el resto de la UI en Firefox)

## Tabla de archivos

| Archivo | Cuándo leerlo |
|---|---|
| `INDEX.md` | Siempre, primero |
| `session_log.md` | Siempre |
| `lessons_learned.md` | Siempre |
| `tech_stack.md` | Siempre |
| `roadmap.md` | Siempre |
| `observations.md` | Siempre |
| `*_archive.md` | Nunca automático — grep puntual si la tarea toca fase vieja |
| `BOOTSTRAP.md` | Solo la primera vez (invocación explícita del usuario) |
| `AUDIT_DRIFT.md` | Solo bajo invocación explícita del usuario (~mensual) |

## Convenciones

- `session_log.md`: 1 sesión en detalle ("ÚLTIMA SESIÓN") + resto comprimido;
  la rotación mueve el detalle a `session_log_archive.md`.
- `lessons_learned.md`: solo reglas de las últimas 2 fases; lo viejo se archiva
  verbatim y queda una línea en el índice de archivadas.
- Referencias cruzadas por número de Regla de Oro (`X.Y`); `tech_stack.md`
  referencia con `(Ref: X.Y)`.
- `observations.md`: resuelta → `observations_archive.md` + línea de cierre
  apuntando a la Regla de Oro.
