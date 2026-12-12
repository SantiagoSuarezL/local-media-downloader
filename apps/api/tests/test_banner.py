"""Startup banner invariants + quiet-start log-level resolution.

The banner prints on every normal (non-verbose) start of the installed exe,
whose console is the default 80-column Windows console: any line past the
budget wraps and wrecks the drawing, so width is a correctness property,
not a cosmetic one.
"""

from local_media_downloader.__main__ import _effective_log_level
from local_media_downloader.banner import BANNER_ART


def test_banner_lines_fit_the_console_budget() -> None:
    lines = BANNER_ART.splitlines()
    assert lines
    assert max(len(line) for line in lines) <= 76


def test_banner_is_pure_braille_with_visible_subject() -> None:
    lines = BANNER_ART.splitlines()
    assert all(0x2800 <= ord(char) <= 0x28FF for line in lines for char in line)
    raised = sum(char != "\u2800" for line in lines for char in line)
    assert raised > 100


def test_quiet_start_silences_only_the_default_level() -> None:
    # Out of the box, a normal start is quiet...
    assert _effective_log_level("INFO", verbose=False, env_explicit=False) == "WARNING"
    # ...--verbose keeps the full logs...
    assert _effective_log_level("INFO", verbose=True, env_explicit=False) == "INFO"
    # ...and an explicit LMD_LOG_LEVEL is the operator's choice either way.
    assert _effective_log_level("DEBUG", verbose=False, env_explicit=True) == "DEBUG"
    assert _effective_log_level("INFO", verbose=False, env_explicit=True) == "INFO"
