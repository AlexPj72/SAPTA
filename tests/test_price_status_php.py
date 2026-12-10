"""pf_price_status() (dashboard/portafoglio.php): test PHP + coerenza del calendario PHP con src/market_calendar.py."""
import json
import shutil
import subprocess
from datetime import time
from pathlib import Path

import pytest

import market_calendar as MC

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'tests' / 'php' / 'test_price_status.php'
pytestmark = pytest.mark.skipif(shutil.which('php') is None, reason='php non installato')


def _php(*args):
    return subprocess.run(['php', str(SCRIPT), *args], capture_output=True, text=True, cwd=ROOT)


def test_casi_di_stato_prezzo():
    r = _php()
    assert r.returncode == 0, r.stdout + r.stderr


def test_calendario_php_uguale_a_market_calendar():
    cal = json.loads(_php('dump').stdout)
    assert cal['verified'] == MC.CALENDAR_VERIFIED_UNTIL.isoformat()
    for php_key, py_key, tz in (('USA', 'USA', 'America/New_York'), ('EU', 'EU', 'Europe/Rome')):
        c = cal[php_key]
        assert c['tz'] == tz
        assert c['open'] == MC._OPEN[py_key].hour * 60 + MC._OPEN[py_key].minute
        assert c['close'] == MC._CLOSE[py_key].hour * 60 + MC._CLOSE[py_key].minute
        assert set(c['holidays']) == {d.isoformat() for d in MC.HOLIDAYS[py_key]}
        assert (c['early'] or {}) == {d.isoformat(): t.hour * 60 + t.minute for d, t in MC.EARLY_CLOSE[py_key].items()}
