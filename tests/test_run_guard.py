"""Run Guard: startup_failure e run in coda senza job (caso reale 7/12/2026 19:15 UTC)."""
from datetime import datetime, timezone

import run_guard as G

NOW = datetime(2026, 12, 7, 19, 25, tzinfo=timezone.utc)


def run(i, created, status='completed', conclusion='success'):
    return {'id': i, 'created_at': created, 'status': status, 'conclusion': conclusion}


SLOW = [run(4, '2026-12-07T19:00:00Z'), run(3, '2026-12-07T19:15:36Z', conclusion='startup_failure'), run(2, '2026-12-07T18:45:00Z')]
FAST = [run(14, '2026-12-07T19:15:36Z', 'queued', None), run(13, '2026-12-07T19:00:00Z')]


def test_startup_failure_rilevata():
    b = G.find_broken_runs(SLOW, lambda i: 0, NOW)
    assert [(r['id'], why) for r, why in b] == [(3, 'startup_failure')]


def test_run_in_coda_senza_job_e_zombie_solo_dopo_la_soglia():
    t27 = datetime(2026, 12, 7, 19, 27, tzinfo=timezone.utc)
    assert [r['id'] for r, _ in G.find_broken_runs(FAST, lambda i: 0, t27)] == [14]                            # in coda da 11 min, 0 job
    assert G.find_broken_runs(FAST, lambda i: 0, datetime(2026, 12, 7, 19, 20, tzinfo=timezone.utc)) == []   # in coda da 4 min: normale
    assert G.find_broken_runs(FAST, lambda i: 2, t27) == []                                                    # ha dei job: non e' zombie


def test_rilancio_solo_se_non_c_e_una_run_sana_dopo():
    ids = {3}
    assert G.needs_redispatch(SLOW[1], SLOW[1:], ids, NOW)                       # dopo la 3 non e' partito nulla
    dopo = run(5, '2026-12-07T19:20:00Z')
    assert not G.needs_redispatch(SLOW[1], [dopo] + SLOW[1:], ids, NOW)          # dopo la 3 e' partita la 5, sana
    vecchia = datetime(2026, 12, 7, 20, 0, tzinfo=timezone.utc)
    assert not G.needs_redispatch(SLOW[1], SLOW[1:], ids, vecchia)               # troppo vecchia: ci pensa il ciclo successivo


class FakeGH:
    def __init__(self, runs):
        self._runs, self.calls = runs, []
    def runs(self, wf, since): return self._runs[wf]
    def jobs_count(self, i): return 0
    def call(self, method, path, body=None): self.calls.append((method, path, body)); return {}


def test_run_guard_rilancia_e_avvisa():
    gh = FakeGH({'sapta_slow.yml': SLOW[1:], 'sapta_fast.yml': [run(13, '2026-12-07T19:00:00Z')]})   # FakeGH: jobs_count = 0
    msgs = []
    assert G.run_guard(gh, 'main', NOW, notify=msgs.append) == 0
    assert ('POST', '/actions/workflows/sapta_slow.yml/dispatches', {'ref': 'main'}) in gh.calls
    assert len(msgs) == 1 and 'workflow rilanciato' in msgs[0]


def test_run_guard_ripulisce_zombie_vecchio_senza_riavvisare():
    zombie = run(14, '2026-12-07T10:00:00Z', 'queued', None)
    gh = FakeGH({'sapta_slow.yml': [], 'sapta_fast.yml': [zombie]})
    msgs = []
    G.run_guard(gh, 'main', NOW, notify=msgs.append)
    assert ('POST', '/actions/runs/14/force-cancel', None) in gh.calls
    assert msgs == [] and not any('dispatches' in c[1] for c in gh.calls)
