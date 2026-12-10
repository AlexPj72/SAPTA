"""
Run Guard: rileva le esecuzioni di Fast/Slow che GitHub non ha mai avviato e le recupera.

Sintomi reali (incidente GitHub Actions del 7/12/2026, run Slow 47899804480 e Fast 47899804446, stesso secondo):
- conclusion = 'startup_failure' (nessun job creato);
- status = 'queued' per sempre, con 0 job (run "zombie").

Cosa fa (ogni 10 minuti, solo API GitHub con GITHUB_TOKEN, nessuna dipendenza esterna):
1. per Fast e Slow guarda le run degli ultimi 3 giorni;
2. segnala le run rotte: startup_failure, oppure in coda da oltre ZOMBIE_AFTER_MIN minuti con zero job;
3. le run zombie vengono annullate (force-cancel, best effort);
4. se la run rotta e' recente (< RECOVER_WINDOW_MIN) e dopo di lei non e' partita nessuna run sana dello stesso workflow,
   rilancia il workflow con workflow_dispatch (lo fa cron-job.org ogni 15 minuti, qui si evita di perdere un ciclo);
5. alert Telegram (stessi secret del watchdog) solo per le run rotte recenti, per non ripetere l'avviso a ogni passaggio.

Non tocca strategie, soglie ne' dati: agisce solo sullo stato delle run.
"""
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

WORKFLOWS = ['sapta_slow.yml', 'sapta_fast.yml']
ZOMBIE_AFTER_MIN = 10
RECOVER_WINDOW_MIN = 20
ALERT_WINDOW_MIN = 30
BAD_CONCLUSIONS = ('failure', 'cancelled', 'startup_failure', 'timed_out', 'action_required', 'stale')


def parse_ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def find_broken_runs(runs, jobs_count, now, zombie_after_min=ZOMBIE_AFTER_MIN):
    """runs: run di UN workflow (dict API GitHub). jobs_count(run_id) -> numero di job. Ritorna [(run, motivo)]."""
    broken = []
    for r in runs:
        if r.get('conclusion') == 'startup_failure':
            broken.append((r, 'startup_failure'))
        elif r.get('status') in ('queued', 'waiting', 'pending'):
            if now - parse_ts(r['created_at']) >= timedelta(minutes=zombie_after_min) and jobs_count(r['id']) == 0:
                broken.append((r, 'in coda senza job'))
    return broken


def needs_redispatch(broken_run, runs, broken_ids, now, window_min=RECOVER_WINDOW_MIN):
    """True se la run rotta e' recente e dopo di lei non c'e' nessuna run sana (non rotta, non fallita/annullata)."""
    created = parse_ts(broken_run['created_at'])
    if now - created > timedelta(minutes=window_min):
        return False
    for r in runs:
        if r['id'] in broken_ids or parse_ts(r['created_at']) <= created:
            continue
        if r.get('conclusion') not in BAD_CONCLUSIONS:
            return False
    return True


class GH:
    def __init__(self, repo, token):
        self.repo, self.token = repo, token

    def call(self, method, path, body=None):
        req = urllib.request.Request(
            f"https://api.github.com/repos/{self.repo}{path}", method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={'Authorization': 'Bearer ' + self.token, 'Accept': 'application/vnd.github+json',
                     'X-GitHub-Api-Version': '2022-11-28', 'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}

    def runs(self, workflow, since):
        q = urllib.parse.quote(f">={since.strftime('%Y-%m-%dT%H:%M:%SZ')}", safe='')
        return self.call('GET', f"/actions/workflows/{workflow}/runs?per_page=100&created={q}")['workflow_runs']

    def jobs_count(self, run_id):
        return self.call('GET', f"/actions/runs/{run_id}/jobs?per_page=1").get('total_count', 0)


def telegram(text):
    token, chat = os.environ.get('TELEGRAM_BOT_TOKEN'), os.environ.get('TELEGRAM_CHAT_ID')
    if not token or not chat:
        return
    try:
        data = urllib.parse.urlencode({'chat_id': chat, 'text': text}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=20)
    except Exception as e:
        print('Invio Telegram fallito:', e)


def run_guard(gh, ref, now=None, notify=telegram):
    now = now or datetime.now(timezone.utc)
    problems = 0
    for wf in WORKFLOWS:
        runs = gh.runs(wf, now - timedelta(days=3))
        broken = find_broken_runs(runs, gh.jobs_count, now)
        ids = {r['id'] for r, _ in broken}
        for r, why in broken:
            age = (now - parse_ts(r['created_at'])).total_seconds() / 60
            print(f"{wf}: run {r['id']} rotta ({why}), creata {r['created_at']} ({age:.0f} min fa)")
            if r.get('status') in ('queued', 'waiting', 'pending'):
                try:
                    gh.call('POST', f"/actions/runs/{r['id']}/force-cancel")
                    print(f"   run {r['id']} annullata (force-cancel)")
                except Exception as e:
                    print(f"   force-cancel fallito: {e}")
            if age > ALERT_WINDOW_MIN:
                continue        # vecchia: ripulita, niente nuovo avviso
            problems += 1
            print(f"::warning title=Run senza job::{wf} run {r['id']}: {why}")
            recovered = 'nessun recupero (e\' gia\' partita una run successiva o e\' troppo tardi)'
            if needs_redispatch(r, runs, ids, now):
                try:
                    gh.call('POST', f"/actions/workflows/{wf}/dispatches", {'ref': ref})
                    recovered = 'workflow rilanciato'
                except Exception as e:
                    recovered = f'RILANCIO FALLITO: {e}'
                    problems += 100
            print('   ' + recovered)
            notify(f"SAPTA RUN GUARD: {wf} run {r['id']} non avviata da GitHub ({why}) alle {r['created_at']}. {recovered}.")
    if problems == 0:
        print('Nessuna run rotta recente.')
    return 1 if problems >= 100 else 0


if __name__ == '__main__':
    sys.exit(run_guard(GH(os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_TOKEN']), os.environ.get('GITHUB_REF_NAME', 'main')))
