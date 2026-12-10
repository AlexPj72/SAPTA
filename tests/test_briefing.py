"""Briefing: fallback deterministico quando Gemini non risponde (503) o risponde in modo non valido."""
import modulo_briefing as M


class _Q:
    def __init__(self, store, name):
        self.store, self.name, self.op, self.payload = store, name, None, None

    def delete(self): self.op = 'delete'; return self
    def insert(self, row): self.op, self.payload = 'insert', row; return self
    def eq(self, *a): return self
    def execute(self):
        if self.op == 'insert':
            self.store.setdefault(self.name, []).append(self.payload)
        return type('R', (), {'data': []})()


class _Sb:
    def __init__(self): self.store = {}
    def table(self, name): return _Q(self.store, name)


def _rows():
    return [
        {'ticker': 'AAA', 'sector': 'x', 'chg_1d': 0.2, 'chg_5d': 0.5, 'gdelt': 0.1, 'earnings': False},
        {'ticker': 'BBB', 'sector': 'x', 'chg_1d': -4.0, 'chg_5d': -6.0, 'gdelt': -0.2, 'earnings': False},
        {'ticker': 'CCC', 'sector': 'x', 'chg_1d': 1.0, 'chg_5d': None, 'gdelt': 0.0, 'earnings': True},
    ]


def test_fallback_deterministico_e_ordinato():
    a = M.fallback_shortlist(_rows(), [], top_n=2)
    b = M.fallback_shortlist(list(reversed(_rows())), [], top_n=2)
    assert a == b                                       # stesso risultato a prescindere dall'ordine in ingresso
    assert [x['ticker'] for x in a] == ['BBB', 'CCC']   # |var| alta e earnings in cima
    assert all(x['motivazione'].startswith(M.FALLBACK_PREFIX) for x in a)


def test_fallback_usa_segnale_sapta():
    sig = {'AAA': {'action': 'BUY', 'rsi': 41.2}}
    out = M.fallback_shortlist(_rows(), [], sig, top_n=3)
    aaa = next(x for x in out if x['ticker'] == 'AAA')
    assert 'ultimo segnale SAPTA BUY' in aaa['motivazione']


def test_validate_shortlist_scarta_risposte_non_valide():
    rows = _rows()
    assert M.validate_shortlist(None, rows) == []
    assert M.validate_shortlist({'ticker': 'AAA'}, rows) == []
    assert M.validate_shortlist([{'ticker': 'ZZZ', 'motivazione': 'x'}], rows) == []
    ok = M.validate_shortlist([{'ticker': 'AAA', 'motivazione': 'm'}, {'ticker': 'AAA', 'motivazione': 'dup'}, 'x'], rows)
    assert ok == [{'ticker': 'AAA', 'motivazione': 'm'}]


def _patch_run(monkeypatch, gemini_result):
    sb = _Sb()
    monkeypatch.setattr(M, 'supabase', sb)
    monkeypatch.setattr(M, 'get_universe', lambda: ['AAA', 'BBB', 'CCC'])
    monkeypatch.setattr(M, 'get_universe_metadata', lambda: {t: {'market': 'IT'} for t in ['AAA', 'BBB', 'CCC']})
    monkeypatch.setattr(M, 'get_daily_changes', lambda: {'AAA': {'chg_1d': 0.2, 'chg_5d': 0.5}, 'BBB': {'chg_1d': -4.0, 'chg_5d': -6.0}, 'CCC': {'chg_1d': 1.0, 'chg_5d': None}})
    monkeypatch.setattr(M, 'get_sectors', lambda: {})
    monkeypatch.setattr(M, 'fetch_macro_headlines', lambda k: ['h1'])
    monkeypatch.setattr(M, 'fetch_gdelt_tone', lambda c: 0.0)
    monkeypatch.setattr(M, 'has_earnings_soon', lambda t: t == 'CCC')
    monkeypatch.setattr(M, 'get_latest_signals', lambda: {})
    monkeypatch.setattr(M, 'call_gemini', lambda p: gemini_result)
    return sb


def test_run_briefing_con_gemini_503_produce_comunque_il_briefing(monkeypatch):
    sb = _patch_run(monkeypatch, None)                  # call_gemini esaurisce i tentativi (503) e ritorna None
    assert M.run_briefing() is True
    righe = sb.store['daily_briefing']
    assert len(righe) == 3 and righe[0]['ticker'] == 'BBB'
    assert all(r['motivazione'].startswith(M.FALLBACK_PREFIX) for r in righe)


def test_run_briefing_con_gemini_ok_non_usa_il_fallback(monkeypatch):
    sb = _patch_run(monkeypatch, [{'ticker': 'AAA', 'motivazione': 'ragionamento AI'}])
    assert M.run_briefing() is True
    assert sb.store['daily_briefing'][0]['motivazione'] == 'ragionamento AI'


def test_call_gemini_503_ritorna_none_dopo_i_tentativi(monkeypatch):
    class R:
        status_code = 503
        def raise_for_status(self):
            import requests
            e = requests.HTTPError('503'); e.response = self; raise e
    calls = []
    monkeypatch.setattr(M, 'GEMINI_API_KEY', 'k')
    monkeypatch.setattr(M.requests, 'post', lambda *a, **k: calls.append(1) or R())
    monkeypatch.setattr(M.time, 'sleep', lambda s: None)
    assert M.call_gemini('p') is None
    assert len(calls) == 4
