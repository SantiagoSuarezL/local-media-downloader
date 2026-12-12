"""Console entrypoint: run the service with Granian (single worker, ASGI)."""

from __future__ import annotations

import contextlib
import os
import sys

from granian import Granian
from granian.constants import Interfaces
from granian.log import LogLevels

from .banner import BANNER_ART
from .config import Settings
from .logging_config import configure_logging
from .security import SecurityError, assert_loopback_host


def _effective_log_level(current: str, *, verbose: bool, env_explicit: bool) -> str:
    """Console level for a normal (non-verbose) start: INFO is silenced.

    ``--verbose`` and an explicit ``LMD_LOG_LEVEL`` both keep the configured
    level untouched; only the out-of-the-box start goes quiet (WARNING), so
    the startup banner is the only thing the double-click user sees.
    """
    if verbose or env_explicit:
        return current
    return "WARNING"


def _ensure_utf8_output() -> None:
    """Best-effort UTF-8 for stdout/stderr (Windows consoles default to cp1252).

    The Braille banner and the JSON logs both carry non-cp1252 text; without
    this the banner crashes the startup print. Streams without
    ``reconfigure`` (redirected/frozen oddities) are left alone.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        with contextlib.suppress(OSError, ValueError):
            reconfigure(encoding="utf-8", errors="replace")


def main() -> None:
    verbose = "--verbose" in sys.argv[1:]
    _ensure_utf8_output()
    settings = Settings.from_env()
    settings.ensure_data_dir()
    level = _effective_log_level(
        settings.log_level,
        verbose=verbose,
        env_explicit="LMD_LOG_LEVEL" in os.environ,
    )
    if level != settings.log_level:
        # The Granian worker rebuilds Settings from the environment inside
        # create_app(); propagate the silenced level there or its INFO logs
        # would come right back despite this process being quiet.
        os.environ["LMD_LOG_LEVEL"] = level
    configure_logging(level)
    try:
        # The bind address is the outermost boundary: if it is not loopback the
        # whole service is exposed to the network, so this fails before binding.
        assert_loopback_host(settings.host)
    except SecurityError as error:
        print(f"error: {error.message}", file=sys.stderr)
        raise SystemExit(1) from error

    if not verbose:
        # flush: stdout is block-buffered when redirected, and the banner is
        # the whole point of a normal start — it must land before serve().
        print(BANNER_ART, flush=True)
        print(
            f"Local Media Downloader — Running on http://{settings.host}:{settings.port}",
            flush=True,
        )
        print("(Deja esta ventana abierta mientras usas la extensión)", flush=True)

    Granian(
        "local_media_downloader.app:app",
        address=settings.host,
        port=settings.port,
        interface=Interfaces.ASGI,
        workers=1,
        log_level=LogLevels(level.lower()),
        # Open SSE streams are in-flight forever: without a kill budget a
        # Ctrl+C would print "Stopping worker-1" and hang until the dashboard
        # tab is closed. Two seconds of grace, then force the worker down.
        workers_kill_timeout=1,
    ).serve()


if __name__ == "__main__":
    main()
