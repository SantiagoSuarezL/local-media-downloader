# Lessons Learned — local-media-downloader

> MEMORIA ACTIVA. Se lee completa al inicio de sesión.
> Reglas de fases viejas: ver `lessons_learned_archive.md` (NO se lee
> automático, solo por grep/keyword si la tarea actual toca esa fase).
> Regla de rotación: este archivo debe contener solo las reglas de las
> últimas 2 fases. Al cerrar una fase nueva, la más vieja de las que
> quedan acá pasa al archivo y se reemplaza por una línea de índice abajo.

## Índice de reglas archivadas

- 10.1 [API / errores]: todo ErrorCode tiene estado HTTP — ver `lessons_learned_archive.md`.
- 10.2 [Tests / e2e]: probar que el puerto es tuyo antes de interpretar respuestas — ver `lessons_learned_archive.md`.
- 10.3 [Tooling / pnpm]: los settings de build scripts se renombran entre versiones mayores — ver `lessons_learned_archive.md`.
- 9.1 [Extensión / permisos]: host_permissions MV3 solo loopback — ver `lessons_learned_archive.md`.
- 1.1 [Tooling / uv]: workspace members — ver `lessons_learned_archive.md`.
- 1.2 [Git / reproducibilidad]: lockfiles se versionan — ver `lessons_learned_archive.md`.
- 1.3 [Proceso / formateo]: formatear tras escribir — ver `lessons_learned_archive.md`.
- 1.4 [Rendimiento]: playbook cloud no se transfiere — ver `lessons_learned_archive.md`.
- 6.1 [Tests / SSE]: streams infinitos por generador, nunca TestClient — ver `lessons_learned_archive.md`.
- 7.1 [Herramientas / PowerShell]: no editar UTF-8 con Set-Content — ver `lessons_learned_archive.md`.
- 8.1 [Git / .gitignore]: anclar patrones de directorio a raíz — ver `lessons_learned_archive.md`.
- 8.2 [API / Web]: el fallback SPA no responde `/api/*` — ver `lessons_learned_archive.md`.
- 12.1 [Retention / tiempo]: el mantenimiento nunca toca `updated_at` — ver `lessons_learned_archive.md`.
- 12.2 [API / FastAPI]: un endpoint que devuelve `Response` no puede anotar `dict` — ver `lessons_learned_archive.md`.
- 14.1 [Python / Protocolos]: presence de miembro no prueba firma (runtime_checkable) — ver `lessons_learned_archive.md`.
- 14.2 [Planner / Executor]: una capability que la estrategia no puede aplicar no viaja como detalle muerto — ver `lessons_learned_archive.md`.

---

## Reglas activas

### Regla de Oro 17.17 [CLI / consola]: todo print de arranque pensado para una consola Windows va con UTF-8 reconfigurado y flush explícito

**Error (Sesión 39, banner Braille de arranque):** dos tropiezos seguidos al imprimir el arte. (a) `UnicodeEncodeError: 'charmap' codec can't encode` — la consola Windows por defecto es cp1252 y el Braille (U+2800–U+28FF) no existe ahí; le pasó primero al script generador temporal. (b) Con stdout redirigido a archivo, el banner no aparecía en absoluto pese a que el server arrancaba y respondía health: Python bufferiza stdout por bloques cuando no es tty, el arte (~2–3 KB < buffer) nunca se vaciaba y el kill del proceso lo perdía.

**Root Cause:** son dos propiedades distintas del stdout de Windows/Python: la codificación por defecto no es UTF-8, y el buffering por línea solo aplica a tty — a un pipe/archivo el primer flush recién ocurre al llenar el buffer o al cerrar el proceso limpiamente (un kill lo pierde).

**Solución:** `_ensure_utf8_output()` en `__main__.py` reconfigura stdout/stderr a UTF-8 (`errors="replace"`, best-effort con `contextlib.suppress` para streams sin `reconfigure`) antes del primer print, y los prints de arranque (banner + línea de estado) llevan `flush=True`. Verificado en runtime robando stdout: sin flush el archivo salía vacío; con flush, 27 líneas Braille puras + estado, y `--verbose` conserva los logs completos. Detalle de la misma sesión: el nivel silenciado del arranque normal se propaga al worker por `LMD_LOG_LEVEL` porque `create_app()` reconstruye `Settings.from_env()` en ese proceso.

**Regla de Oro:** *Todo texto que el proceso principal imprime para una consola Windows (banner, estado, errores) va después de reconfigurar la salida a UTF-8 y con `flush=True`: un print sin flush a un stdout redirigido es un print que no existe hasta que el buffer se llene o el proceso cierre bien — y un kill se lo lleva.*

### Regla de Oro 17.16 [CI / herramientas externas]: un asset de una release rolling nunca se hardcodea — se resuelve por la API el día del build

**Error (Sesión 39, runs de release y CI de v0.1.4):** 404 Not Found al descargar FFmpeg en `release.yml` y en ambos jobs de `ci.yml` — el zip `ffmpeg-n9.0-latest-win64-gpl-9.0.zip` (y su par linux64) ya no existía en BtbN/FFmpeg-Builds.

**Root Cause:** el tag `latest` de BtbN es una release rolling: al publicar assets nuevos (`n9.1`, `master`), los versionados viejos (`n9.0`) se dropean. Todo workflow que construye la URL de descarga por nombre hardcodeado muere sin ningún cambio en el repo — pasó dos veces (release primero, CI después) porque la corrección inicial no se propagó al otro workflow.

**Solución:** resolver el asset vía `releases/tags/latest` usando `browser_download_url`: preferir `ffmpeg-master-latest-<plataforma>-gpl`, con fallback al `ffmpeg-n*-latest-<plataforma>-gpl-*` de versión más alta (conserva la clase ≥9.x que exige el demuxer WebP, Regla 17.3), y fallar explícito si no hay ninguno. Misma resolución en `release.yml` (win64) y en `ci.yml` (linux64 vía Python stdlib + descubrimiento del dir extraído; win64 vía pwsh). Verificado contra la API real en ambos sabores.

**Regla de Oro:** *Si una herramienta externa publica una release rolling, el workflow resuelve el asset por la API el día del build (preferido + fallback a la línea estable más alta) — un nombre de asset hardcodeado es un 404 con fecha de vencimiento desconocida, y hay que buscarlo en TODOS los workflows que descargan la herramienta, no solo en el que falló primero.*

### Regla de Oro 17.15 [Extensión / packaging]: el ZIP de una extensión nace POSIX o no nace — Compress-Archive en Windows rompe Firefox en silencio

**Error (Sesión 39, reporte del usuario en LibreWolf con v0.1.2):** el XPI se instalaba "posiblemente dañado"; forzando la instalación, el popup devolvía `moz-extension://…/src/popup/index.html` no encontrado y los íconos no aparecían — con todos los archivos presentes en el dist. El arreglo manual con `web-ext build` funcionó de una.

**Root Cause:** tres capas. (1) El manifiesto declaraba solo `background.service_worker`: Firefox no soporta esa clave en MV3 (MDN, bug 1573659) y sin `browser_specific_settings.gecko.id` la instalación permanente falla. (2) El release zipeaba con `Compress-Archive` en Windows, que escribe entradas con separadores `\`; Firefox busca rutas POSIX y no las encuentra. `tar -tf` normaliza los nombres y lo esconde — y `zipfile` al LEER en Windows también reescribe `\`→`/`, así que ni un validador ingenuo basado en `ZipInfo` lo detecta. (3) Un XPI sin firmar no se instala permanente en Firefox stock (solo con `xpinstall.signatures.required=false` o como temporal).

**Solución:** manifiesto único con el patrón cross-browser de MDN (`background.scripts` + `service_worker` juntos: Chrome ≥121 usa el service worker e ignora `scripts`; Firefox usa `scripts`), Gecko ID estable `local-media-downloader@chommclitos.dev` con `data_collection_permissions.required: ["browsingActivity"]` anidado bajo `gecko` (sin `strict_min_version`), `web-ext` como devDependency para lint/build/sign (`--channel=unlisted` condicional a los secrets AMO; si firma y falla, el run falla — el unsigned jamás sustituye en silencio) y `packaging/validate_extension.py`, que lee los nombres del directorio central CRUDO del ZIP + test de regresión con un ZIP malo construido byte a byte. Verificado: `web-ext lint` 0 errores (1 warning esperado `BACKGROUND_SERVICE_WORKER_IGNORED`); AMO aprobó y la XPI firmada 0.1.4 se instaló correctamente (confirmado por el usuario).

**Regla de Oro:** *Un artefacto de extensión se genera con una herramienta multiplataforma que escriba entradas POSIX (`web-ext build`) y se valida leyendo los nombres CRUDOS del ZIP, nunca a través de una capa que normalice separadores. En MV3 cross-browser, `scripts` y `service_worker` van juntos en un solo manifiesto, el ID de Gecko es permanente desde el primer firmado, y "unsigned" se rotula como desarrollo — jamás se presenta un sustituto silencioso de un artefacto firmado que falló.*

### Regla de Oro 17.14 [Jobs / estado]: el éxito terminal limpia el error — una fila COMPLETED nunca reporta una falla vieja

**Error (Sesión 38, reporte del usuario con la app instalada v0.1.1):** un job COMPLETED al 100% con su .mp3 en disco mostraba `SOURCE_UNAVAILABLE` en Job details. El archivo estaba bien; el error era rancio.

**Root Cause:** el job falló una vez (SOURCE_UNAVAILABLE transitorio) y el reintento automático completó (Attempts: 1), pero `transition()` escribía errores con `COALESCE(?, error_code)` — solo podía SETEARLOS, nunca limpiarlos. El paso a COMPLETED no lleva args de error, así que el viejo persistió, y JobDetails pinta la caja de error siempre que `error_code` no es nulo. `reset_for_retry` (manual) sí limpiaba; la vía automática no tenía equivalente.

**Solución:** `CASE WHEN target = COMPLETED THEN NULL` para `error_code`/`error_message` dentro de `transition()` — invariante centralizada, ningún caller puede olvidarla. Solo COMPLETED limpia: FAILED/CANCELLED conservan su error (el retry manual lo lee). Tests: COMPLETED limpia tras RETRY_WAIT con error; CANCELLED conserva.

**Regla de Oro:** *Los campos de error describen el último desenlace, no la historia (esa vive en `job_events`): el UPDATE que los escribe debe poder ponerlos en NULL en el éxito terminal, o el primer reintento exitoso deja un error permanente junto al 100%.*

### Regla de Oro 17.13 [Packaging / frozen]: el exe frozen honra `exe -m yt_dlp` por runpy — el bootloader ignora `-m` y sin dispatch bootea un servidor anidado

**Error (Sesión 37, reporte del usuario con la app instalada v0.1.0):** popup en Offline persistente + check lento (`signal is aborted without reason`) con el backend corriendo, y — peor, sin reportar — descargas/resolves rotos en frozen: todo spawn de yt-dlp booteaba un servidor anidado en el mismo puerto.

**Root Cause:** el backend spawnea yt-dlp como `sys.executable -m yt_dlp` (adapter + probes comparten `yt_dlp_argv()`), pero el bootloader de PyInstaller no procesa `-m`: el exe frozen arrancaba `main()` ignorando los args. Cada /health quemaba 2 s (probe `--version`) + 10 s (`extractor.version`) en servidores anidados, y cada uno fugaba su worker huérfano con double-bind (17.9). Segunda capa: `yt_dlp.__main__` solo lo importa runpy (invisible al análisis) y los ~900 extractores cargan por importlib — el hook upstream de yt-dlp no los colecta, así que ni el dispatch solo bastaba. Tercera: runpy con `alter_sys` solo reescribe `argv[0]`; hay que trimmiar el prefijo `-m yt_dlp` a mano o yt-dlp lo recibe como opción inválida.

**Solución:** `_run_bundled_module()` en `lmd_entry.py` (solo en frozen): trim de argv + `runpy.run_module("yt_dlp", run_name="__main__", alter_sys=True)`; `lmd.spec` suma `yt_dlp.__main__` + `collect_submodules("yt_dlp.extractor")`. La prueba de que los extractores viajan no es el build verde sino `exe -m yt_dlp --list-extractors` contando igual que en dev (1752/1752). Verificado: cold /health frozen 2226 ms (antes: timeouts garantizados), warm 4 ms.

**Regla de Oro:** *Si el runtime spawnea `sys.executable -m <mod>`, el entrypoint frozen despacha ese `-m` por runpy con trim de argv — si no, cada spawn bootea la app anidada en el mismo puerto. Y lo que el análisis estático no ve (runpy-only `__main__`, plugins por importlib) se declara a mano en el spec y se verifica contando en el binario real, no mirando el log del build.*

### Regla de Oro 17.12 [CI / artifacts]: `upload-artifact` anida por ancestro común — el artifact de un release se stagea PLANO

**Error (Sesión 36, segundo run rojo del tag v0.1.0, run 38078927399):** el release se creó como draft pero la subida de assets murió con `read release-assets\installer: Incorrect function` — `gh` recibió un DIRECTORIO como asset.

**Root Cause:** `upload-artifact@v4` con múltiples paths preserva el árbol relativo al **ancestro común** de todos los matcheados. Con `dist/installer/*.exe` + `dist/*.zip`, el LCA es `dist/` y el artifact queda con `installer/…exe` adentro de una carpeta; al descargar, el glob `release-assets/*` del publish expande a esa carpeta, no al exe. Bonus gh: crea el release como draft, sube assets, y si la subida falla **borra el draft** (rollback) — no queda release a medias que limpiar, pero el fallo es silencioso respecto del porqué.

**Solución:** stagear los archivos del release en un único directorio plano (`release-out/`) y subir `release-out/*` — LCA = el directorio, archivos en la raíz del artifact. Fail-fast si el staging quedó vacío.

**Regla de Oro:** *Cuando un artifact alimenta un glob del consumidor, se stagea en UN directorio plano: `upload-artifact` anida por ancestro común y el glob aguas abajo entrega carpetas disfrazadas de assets. Y `gh release create` con archivos es todo-o-nada (draft + rollback): un asset que falla no deja release parcial, solo un run roto sin explicación visible.*

### Regla de Oro 17.11 [CI / gh]: un job de Actions que usa `gh` sin checkout debe pasar `--repo` — la detección automática es `git`

**Error (Sesión 36, run 38077832131 del tag v0.1.0):** el job `publish` del workflow Release falló con `failed to run git: fatal: not a git repository` a los 4 segundos — con el build ya verde y los artefactos subidos.

**Root Cause:** `gh release create` resuelve owner/repo con la detección de remotes de git, que necesita un `.git` presente. El job `publish` deliberadamente no tiene `actions/checkout` (solo descarga artefactos), así que `gh` no tenía de dónde sacar el repo y abortó antes de crear nada.

**Solución:** `--repo "${{ github.repository }}"` explícito en el comando (equivalente: env `GH_REPO`); no hace falta agregar un checkout solo para complacer a `gh`.

**Regla de Oro:** *Todo paso de Actions que invoca `gh` en un job sin checkout pasa `--repo ${{ github.repository }}` (o `GH_REPO`): la detección de repo de gh es un subproceso de git, y sin `.git` el paso muere con un error que no menciona ni a gh ni al release. Y si hay que repetir un run de tag tras fixear el workflow, el tag se mueve al commit del fix — un job re-ejecuta el workflow del commit del tag, no el de main.*

### Regla de Oro 17.10 [Packaging / frozen]: un servidor que spawnea workers con multiprocessing necesita `freeze_support()` en el entrypoint — y el smoke de un exe captura su salida

**Error (Sesión 36, run 38026191613 del workflow Release):** el smoke del bundle frozen en CI falló con `frozen bundle never served its banner` — el exe corría pero `/api/v1` nunca respondía, sin ningún log para diagnosticar (el paso solo esperaba 2 minutos y tiraba el throw).

**Root Cause:** Granian sirve con `MPServer` en builds con GIL (`BUILD_GIL True` en 3.12) y spawnea el worker con `multiprocessing` spawn **aunque `workers=1`** (el "proceso nieto" de la Sesión 35). En un exe frozen, spawn re-ejecuta `sys.executable` — o sea, la app entera — como hijo: sin `multiprocessing.freeze_support()` en el entrypoint, el "worker" arrancaba otro servidor en vez del worker y el banner jamás se servía. Es el requisito canónico de PyInstaller para cualquier app que use multiprocessing en Windows; el shim `lmd_entry.py` se creó en Fase 16 sin él porque el smoke nunca llegó a correr en aquella máquina.

**Solución:** `multiprocessing.freeze_support()` como primera instrucción del bloque `if __name__ == "__main__"` en `lmd_entry.py` (antes de importar nada más). El smoke del workflow además ahora hace fail-fast si el exe muere (`HasExited`) y redirige stdout/stderr a archivos que se dumpean en cualquier fallo — un smoke ciego ante un proceso que ni siquiera vive no diagnostica nada. Verificado de punta a punta localmente: build frozen → boot → banner al instante → shell con token → árbol exe+1 worker → kill limpio.

**Regla de Oro:** *Todo exe frozen cuyo runtime spawnea procesos (Granian/uvicorn-workers/anything multiprocessing) llama `freeze_support()` antes de cualquier otra cosa en su entrypoint — y todo smoke de un binario externo redirige y dumpea su stdout/stderr: la diferencia entre "never served its banner" y la línea de log que explica el porqué es todo el tiempo de debug.*

### Regla de Oro 17.9 [Dev / Windows]: matar el wrapper `uv` deja python huérfano, y dos servidores pueden escuchar el MISMO puerto por SO_REUSEADDR

**Error (Sesión 34, verificación end-to-end):** tras fixear el serving de fuentes, el curl contra el servidor "nuevo" seguía recibiendo el HTML viejo — el fix parecía no funcionar pese a estar corriendo el proceso correcto.

**Root Cause:** `Stop-Process` sobre el PID de `uv run` mata el wrapper, no al hijo `python.exe` (Granian). El proceso viejo quedó como dueño del puerto, el nuevo attacheó al mismo por SO_REUSEADDR, y las conexiones fueron todas al viejo. El mismo patrón de huérfanos ya había dejado 5 ffmpeg zombie en la reserva de Fase 16: es el segundo aviso de esta máquina.

**Solución:** antes de interpretar la respuesta de un puerto, verificar el dueño del socket por PID (`Get-NetTCPConnection ... OwningProcess`); matar el árbol por CommandLine (`Win32_Process` matcheando `local_media_downloader`), no por PID del wrapper; y ante cualquier duda, puerto fresco en vez de reutilizar.

**Regla de Oro:** *Toda verificación contra un servidor real en Windows empieza comprobando el PID dueño del puerto y termina matando por CommandLine: el wrapper deja huérfano al backend, un SO_REUSEADDR hace que tu curl lea el proceso equivocado, y el fix correcto parecerá rojo. Es la aplicación de 10.2 (probar que el puerto es tuyo) a la vida del dev loop.*

### Regla de Oro 17.8 [Web / Serving]: un asset nuevo del dist root detrás del catch-all SPA llega como `text/html` — el test asserta content-type, no status

**Error (Sesión 34, self-host de Archivo):** los `fonts/*.woff2` y el favicon nuevo pedidos al servicio recibían el shell HTML con 200; la fuente "no funcionaba" sin ningún error visible y el dashboard caía silenciosamente al stack del sistema.

**Root Cause:** `_mount_web_ui` solo montaba `/assets` + el fallback SPA; cualquier archivo copiado por Vite al dist root caía al catch-all y se respondía como shell. Un 200 con bytes de HTML no grita: el parser de fuentes del navegador lo descarta en silencio y `font-display: swap` lo tapa encima.

**Solución:** `web_index` resuelve el path contra el dist root y sirve el archivo real con `FileResponse` + media type explícito (`.svg`/`.woff2` — el registry MIME de Windows no conoce woff2); `index.html` queda excluido (es la única vía que inyecta el token); traversal bloqueado por `resolve()` + `relative_to`. Test de regresión: content-type + bytes exactos + que `/index.html` llegue CON el token.

**Regla de Oro:** *Cuando agregues un asset al dist root de una SPA con catch-all, el test que lo cubre asserta content-type y bytes — un 200 con el shell pasa disfrazado de éxito. Y `index.html` nunca se sirve como archivo: es la única vía que inyecta el token.*

### Regla de Oro 17.7 [Tests / entorno]: un test de resolución de herramientas tiene que stagear la herramienta que dice probar

**Error (Sesión 33, CI rojo en ambos OS al primer push):** `test_only_the_version_line_is_reported` afirmaba que las 4 herramientas reportan su primera línea, pero daba por hecho que Deno resuelve. Localmente resuelve (el dev tiene `node_modules/.bin/deno`); el job `backend` de CI **no corre `pnpm install`** (eso es del job `frontend`), así que ahí `find_deno()` devuelve `None` y la aserción recibía `None != "1.2.3"`. Verde local, rojo en CI, en los dos OS.

**Root Cause:** el test mezcló dos responsabilidades: verificar el recorte de la salida **y** afirmar la presencia del binario. La presencia depende del entorno (dev con pnpm vs CI sin pnpm), el recorte no: un test que depende del entorno es una apuesta por tu máquina.

**Solución:** el test stagea el Deno que dice probar (los 11 tests de `test_diagnostics.py` stagean lo que necesitan). Verificación sin esperar a CI: `Rename-Item node_modules\.bin\deno deno.hidden` → 11 passed → restaurar.

**Regla de Oro:** *Si un test depende de una resolución de binario, stageá el binario en `tmp_path`/`monkeypatch` en vez de confiar en el entorno: el job de CI del backend no instala dependencias de pnpm, y un test verde local que muere en CI es la forma más cara de aprender la lección (mismo origen que 17.3, pero por presencia y no por versión).*

### Regla de Oro 17.6 [Diagnostics / herramientas]: el detector y el adapter resuelven binarios con la MISMA función

**Error (Sesión 33, reporte del usuario):** la pestaña Diagnostics mostraba `deno: no` y `yt_dlp_ejs: no` mientras el servicio funcionaba: `detect_tools` probaba `"ffmpeg"`/`"deno"`/... por `PATH`, pero el runtime nunca usa el PATH (Deno se resuelve en `node_modules/.bin` vía `find_deno()`, ffmpeg en el venv). El reporte describía una máquina que no era la que corría los procesos.

**Root Cause:** la resolución se implementó dos veces con criterios distintos. `adapters/tool_paths.py` (override → bundle → node_modules → venv → PATH) es la fuente de verdad, pero `diagnostics.py` la esquivó con nombres de ejecutable sueltos — el invariante de "no depender del PATH global" quedó escrito en `tech_stack.md` pero nunca se aplicó al detector. Además el probe de EJS leía `__version__`, atributo que el paquete no expone (es `version`), así que un EJS instalado se reportaba ausente igual.

**Solución:** `detect_tools` compone sus argv con `yt_dlp_argv()`/`find_deno()`/`ffmpeg_argv()`/`ffprobe_argv()` (los mismos del adapter) y `_ejs_version()` acepta ambas grafías; se sigue reportando solo la primera línea de salida para no filtrar paths (health es reachable sin token). `tests/test_diagnostics.py` (11 tests) fija que el argv del probe ES el argv del adapter, que Deno fuera del PATH igual se detecta, y que timeout/ausencia se reportan `detected: false`.

**Regla de Oro:** *Un diagnóstico que resuelve herramientas por su cuenta describe un entorno que no existe: el probe tiene que componerse con la misma función de resolución que usa el runtime (test que lo fije), y "detected" significa "lo va a ejecutar", no "lo encuentro en el PATH".*

### Regla de Oro 17.5 [Adapters / CLI]: el prefijo de tipo de un `--progress-template` lo consume la herramienta, y el test que arma la línea a mano valida la suposición

**Error (Sesión 33, reporte del usuario):** Downloaded / Speed / ETA siempre `—` y la barra en vivo nunca se movía (solo saltaba 0→100% al completar, desde el valor persistido en DB). El parser exigía líneas con prefijo `download:lmd\x1f`; el `TEMPLATE` de `adapters/progress.py` empezaba con `"download:"`, pero en `--progress-template` ese `download:` es la CLAVE del tipo de salida (`progress_template["download"]`) y yt-dlp la consume: lo que se imprime empieza en `lmd\x1f`. Toda línea de progreso se descartaba en silencio (`parse_progress_line` devuelve `None` y el loop sigue).

**Root Cause:** el test construía la línea con `_line()` replicando la suposición equivocada, así que la suite entera pasaba con el protocolo roto (mismo patrón que 17.1/17.2: el test fijaba la implementación, no el contrato con la herramienta). El parser era correcto; el que mentía era el template.

**Solución:** el template ya no lleva prefijo de tipo (ni el `\n` final, que `--newline` ya pone) y `parse_progress_line` matchea `RECORD_PREFIX`. El contrato nuevo se verifica con las piezas reales de yt-dlp: `parse_options([...])` devuelve `progress_template["download"]` (prueba de que el prefijo se consume) y `YoutubeDL.evaluate_outtmpl` renderiza la línea como lo hace `_report_progress_status` (incluido el `NA` de los campos ausentes) — `test_rendered_record_from_ytdlp_option_parsing_parses`. Verificado end-to-end contra la herramienta real: 0 registros antes, 15 con bytes/velocidad/ETA después.

**Regla de Oro:** *Cuando el protocolo de progreso lo produce una herramienta externa, el test tiene que producir la línea con la herramienta (su parser de opciones y su renderer de templates), no con un f-string que replica lo que creemos que imprime: un test que arma la línea a mano valida la suposición, no el contrato.*

### Regla de Oro 17.4 [Servicio / shutdown]: un stream infinito más kill-timeout deshabilitado = Ctrl+C que no para

**Error (Sesión 32, test usuario):** Ctrl+C sobre el backend imprimía `[INFO] Stopping worker-1` y la terminal nunca devolvía el prompt mientras el dashboard estuviera abierto.

**Root Cause:** `/api/v1/events` es un SSE que espera `queue.get()` para siempre → una pestaña abierta del dashboard deja a ese task in-flight indefinidamente. Granian con `workers_kill_timeout=None` (el default) espera al worker SIN límite: el graceful shutdown nunca termina de matar al worker.

**Solución:** `workers_kill_timeout=1` en la llamada a `Granian` en `__main__.py` (1 s de grace, luego kill del worker). Ojo: en Windows un Ctrl+C real no se replica fácil en tests automáticos — los eventos de consola no viajan por pipes (`send_signal(SIGINT)` falla salvo `CTRL_C_EVENT` con `CREATE_NEW_PROCESS_GROUP`), así que la verificación de este fix vive en el test manual del Ctrl+C del usuario.

**Regla de Oro:** *Todo servidor con streams infinitos (SSE/WebSocket) configura su kill-timeout explícito en el mismo commit que introduce el stream — el default "disabled" de Granian convierte un Ctrl+C en un hang si hay vivo cualquier cliente con stream abierto.*

### Regla de Oro 17.3 [Adapters / compat]: un archivo válido con sub-frames voltea al demuxer viejo — CI usa binarios de la clase pineada

**Error:** instalar ffmpeg en CI ubuntu destapó `sticker-webp` en rojo: ffprobe 0x0 + `Decode error rate 1 exceeds maximum` sobre un archivo VÁLIDO (canvas VP8X 512x512, 10 KB, gyan 9.0.1 lo lee perfecto).

**Root Cause:** libwebp recorta cada frame al bbox no-transparente y emite ANMF sub-frames con offset (nuestro pad transparente lo provoca siempre). El demuxer/decoder nativo ≤8.x no tolera esos sub-frames (dims 0, decode EINVAL en todos los frames); 9.x sí. Ni apt ni johnvansickle-7.0.2 servían (este último, además, sin libsvtav1 para el test AV1).

**Solución (Sesión 29):** CI ubuntu+windows con BtbN n9.0 static pineado (misma clase que el bundle 9.0.1) → 547 passed en ambos OS; más robustez real: dims 0→None en el parse (el contrato probe.py dice que ausencia es None), fallback a coded dims, y `validate()` rellena dims desconocidas desde frames decodeados (showinfo, fail closed) para usuarios con ffmpeg viejo.

**Regla de Oro:** *Si el producto emite un formato con features que los demuxers viejos no leen, CI corre con binarios de la misma clase que los pineados en el bundle — un apt de 2 años vuelve rojo un archivo válido. Y dimensión 0 del probe es ausencia (None), nunca un tamaño.*

### Regla de Oro 17.2 [Web / Dev]: el proxy dev debe presentar el Host del backend, no el de Vite

**Error:** con `pnpm dev` (:5173) + backend (:8765), el dashboard daba 403 `INVALID_HOST` en `/api/v1/jobs` y `/api/v1/events`. En producción (:8765 sirviendo el build) funcionaba.

**Root Cause:** el proxy de Vite tenía `changeOrigin: false`, así que el backend recibía `Host: 127.0.0.1:5173` y `validate_host(expected_port=8765)` lo rechazaba por puerto. El comentario del proxy ("same origin, no allowance needed") describía la intención pero el flag hacía exactamente lo contrario.

**Solución (Sesión 28):** `changeOrigin: true` en `apps/web/vite.config.ts` + comentario que cita el check. El `Origin: http://127.0.0.1:5173` que el browser sí manda pasa `validate_origin` (solo exige host loopback, no puerto). Nota: en dev el token igual viene por cookie (hay que abrir :8765 una vez para que FastAPI la fije; las cookies ignoran el puerto).

**Regla de Oro:** *Si el backend valida el puerto del `Host`, el proxy dev lleva `changeOrigin: true` sí o sí — con `false` el backend ve el puerto de Vite y todo `/api/*` da 403. Y el comentario del proxy debe nombrar el check que lo exige, no solo la intención.*

### Regla de Oro 17.1 [Adapters / errores]: el texto DNS de un fallo cambia con la plataforma — matcheá la causa, no el wrapper

**Error:** CI rojo desde Fase 13 sin que nadie lo mirara (Sesión 27): el smoke fallaba SOLO en `backend ubuntu-latest` — `POST /api/v1/resolve` con URL `.invalid` devolvía 503 TOOL_OUTDATED cuando el test exige {502, 504}. En Windows pasaba.

**Root Cause:** glibc dice "Name or service not known" (urllib3: "Failed to resolve") y Winsock dice "getaddrinfo failed". `_NETWORK` solo conocía la variante Windows, así que en Linux la línea `Unable to download webpage: ... Name or service not known` caía en `_BROKEN_EXTRACTOR` → TOOL_OUTDATED. Mismo host, distinto ErrorCode según el OS.

**Solución (Sesión 27):** `_NETWORK` suma `name or service not known|failed to resolve|name resolution` (la regla ya estaba antes que `_BROKEN_EXTRACTOR`, el orden no se tocó) + 2 filas de regresión en `test_adapter_errors.py` con stderr estilo glibc que también contiene "Unable to download webpage" (prueban que la causa específica gana por orden).

**Regla de Oro:** *Si clasificás stderr de una herramienta externa por regex, cada causa necesita sus variantes por plataforma (glibc vs Winsock como mínimo); y el test de regresión debe incluir la línea wrapper completa para probar que la causa específica gana por orden de reglas.*
