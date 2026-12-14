# -*- coding: utf-8 -*-
"""
:Module:            tests.conftest
:Synopsis:          Configure optional fully isolated artifact validation
:Created By:        Jeff Shurtliff
:Last Modified:     Jeff Shurtliff (via Claude Opus 5.5)
:Modified Date:     14 Dec 2026
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from obfuscidian import constants as const

# Opt-in only: GitHub-hosted Windows runners always hold an elevated token, which the
# unelevated qualification checks rightly refuse. Without this variable those checks
# still fail loudly; with it, marked tests are reported as skipped, never as passed.
ENV_SKIP_ELEVATED_WINDOWS = 'OBFUSCIDIAN_CI_SKIP_ELEVATED_WINDOWS_TESTS'
UNELEVATED_MARKER = 'requires_unelevated_windows'


@pytest.fixture(autouse=True)
def suppress_live_update_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep ordinary commands and child processes offline; notifier tests opt into mocks."""
    monkeypatch.setenv(const.ENV_SUPPRESS_UPDATE_NOTICE, '1')


def pytest_addoption(parser: pytest.Parser) -> None:
    """Accept fresh artifacts and an offline dependency wheelhouse."""
    parser.addoption('--artifact-dir', type=Path, help='Directory containing exactly one fresh wheel and sdist.')
    parser.addoption('--wheelhouse', type=Path, help='Offline dependency wheels for fully isolated installation tests.')
    parser.addoption(
        '--owner-vm-two-account',
        action='store_true',
        help='Explicit interactive synthetic owner fixture with existing standard ObfOwnerA/ObfOwnerB VM accounts.',
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register the unelevated-token marker."""
    config.addinivalue_line(
        'markers',
        f'{UNELEVATED_MARKER}: requires an existing unelevated Windows token; '
        f'skipped on elevated hosts only when {ENV_SKIP_ELEVATED_WINDOWS}=1.',
    )


def _elevated_windows() -> bool:
    """Report whether this process holds an elevated Windows token."""
    if sys.platform != 'win32':
        return False
    import ctypes

    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip unelevated-only Windows proof on opted-in elevated hosts, such as hosted CI."""
    if os.environ.get(ENV_SKIP_ELEVATED_WINDOWS) != '1' or not _elevated_windows():
        return
    skip = pytest.mark.skip(
        reason=f'Elevated token; unelevated Windows proof is not qualified here ({ENV_SKIP_ELEVATED_WINDOWS}=1).'
    )
    for item in items:
        if item.get_closest_marker(UNELEVATED_MARKER):
            item.add_marker(skip)
