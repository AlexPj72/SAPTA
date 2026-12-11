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
    vecchia = datetime(2026, 12, 7, 20, 30, tzinfo=timezone.utc)                  # 75 min dopo: oltre RECOVER_WINDOW_MIN (60; prima 20)
    assert not G.needs_redispatch(SLOW[1], SLOW[1:], ids, vecchia)               # troppo vecchia: ci pensa il ciclo successivo


class FakeGH:
    """GitHub finto. prev_alerts: ID gia' segnalati da passaggi precedenti del guard (annotazioni 'Alert inviato')."""
    def __init__(self, runs, prev_alerts=()):
        self._runs, self.calls, self.prev_alerts = runs, [], prev_alerts
    def runs(self, wf, since): return self._runs[wf]
    def jobs_count(self, i): return 0
    def call(self, method, path, body=None):
        if method == 'GET' and '/workflows/sapta_run_guard.yml/runs' in path:
            return {'workflow_runs': [{'id': 900}, {'id': 901}]}                      # 900 = passaggio precedente, 901 = corrente
        if method == 'GET' and path.startswith('/actions/runs/900/jobs'):
            return {'jobs': [{'id': 7000}]}
        if method == 'GET' and path.startswith('/check-runs/7000/annotations'):
            return [{'title': 'Alert inviato', 'message': f'run {i}'} for i in self.prev_alerts] + [{'title': 'Run senza job', 'message': 'altro'}]
        self.calls.append((method, path, body))
        return {}


def test_run_guard_rilancia_e_avvisa():
    gh = FakeGH({'sapta_slow.yml': SLOW[1:], 'sapta_fast.yml': [run(13, '2026-12-07T19:00:00Z')]})   # FakeGH: jobs_count = 0
    msgs = []
    assert G.run_guard(gh, 'main', NOW, notify=msgs.append, current_run_id=901) == 0
    assert ('POST', '/actions/workflows/sapta_slow.yml/dispatches', {'ref': 'main'}) in gh.calls
    assert len(msgs) == 1 and 'workflow rilanciato' in msgs[0]


def test_run_guard_ripulisce_zombie_vecchio_senza_riavvisare():
    zombie = run(14, '2026-12-07T10:00:00Z', 'queued', None)
    gh = FakeGH({'sapta_slow.yml': [], 'sapta_fast.yml': [zombie]})
    msgs = []
    G.run_guard(gh, 'main', NOW, notify=msgs.append, current_run_id=901)
    assert ('POST', '/actions/runs/14/force-cancel', None) in gh.calls
    assert msgs == [] and not any('dispatches' in c[1] for c in gh.calls)


def test_parse_alerted_ids():
    ann = [{'title': 'Alert inviato', 'message': 'run 3'}, {'title': 'Alert inviato', 'message': 'run 47899804480'},
           {'title': 'Run senza job', 'message': 'sapta_slow.yml run 99: startup_failure'}, {'title': 'Alert inviato', 'message': 'testo senza id'}]
    assert G.parse_alerted_ids(ann) == {3, 47899804480}
    assert G.parse_alerted_ids(None) == set()


def test_alert_deduplicato_per_id_di_run():
    gh = FakeGH({'sapta_slow.yml': SLOW[1:], 'sapta_fast.yml': [run(13, '2026-12-07T19:00:00Z')]}, prev_alerts=[3])
    msgs = []
    G.run_guard(gh, 'main', NOW, notify=msgs.append, current_run_id=901)
    assert msgs == []                                                               # la run 3 e' gia' stata segnalata
    assert not any('dispatches' in c[1] for c in gh.calls)                          # e gia' trattata: niente secondo rilancio


def test_alert_marcato_solo_se_inviato(capsys):
    gh = FakeGH({'sapta_slow.yml': SLOW[1:], 'sapta_fast.yml': []})
    G.run_guard(gh, 'main', NOW, notify=lambda m: True, current_run_id=901)
    assert '::notice title=Alert inviato::run 3' in capsys.readouterr().out
    gh2 = FakeGH({'sapta_slow.yml': SLOW[1:], 'sapta_fast.yml': []})
    G.run_guard(gh2, 'main', NOW, notify=lambda m: False, current_run_id=901)      # Telegram non inviato: non marcare, si riprova
    assert 'Alert inviato' not in capsys.readouterr().out


def test_finestra_di_recupero_ampia_e_guard_in_ritardo():
    assert G.RECOVER_WINDOW_MIN == 60 and G.ALERT_WINDOW_MIN == 180
    sf = run(3, '2026-12-07T19:15:36Z', conclusion='startup_failure')
    tardo = datetime(2026, 12, 7, 20, 5, tzinfo=timezone.utc)                       # guard in ritardo di 50 min: prima (20 min) non rilanciava
    assert G.needs_redispatch(sf, [sf], {3}, tardo)
    gh = FakeGH({'sapta_slow.yml': [sf], 'sapta_fast.yml': []})
    msgs = []
    G.run_guard(gh, 'main', tardo, notify=msgs.append, current_run_id=901)
    assert ('POST', '/actions/workflows/sapta_slow.yml/dispatches', {'ref': 'main'}) in gh.calls and len(msgs) == 1
    molto_tardo = datetime(2026, 12, 7, 21, 45, tzinfo=timezone.utc)                # 150 min: avvisa ma non rilancia (troppo vecchia)
    gh2 = FakeGH({'sapta_slow.yml': [sf], 'sapta_fast.yml': []})
    msgs2 = []
    G.run_guard(gh2, 'main', molto_tardo, notify=msgs2.append, current_run_id=901)
    assert len(msgs2) == 1 and not any('dispatches' in c[1] for c in gh2.calls)
