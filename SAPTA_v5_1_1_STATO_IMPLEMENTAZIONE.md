# SAPTA v5.1.1 — Stato Implementazione (tracking)

> Aggiornato: sessione del 13/09/2026 (segue sessione del 12/09/2026).
> Da questa sessione in poi Claude ha accesso diretto a Supabase (MCP) e al
> repo GitHub (via token temporaneo passato dall'utente, valido solo per la
> sessione), quindi la verifica non passa più solo dai log riportati in chat
> ma da query/comandi diretti. Il file resta comunque un tracking, non
> l'unica fonte di verità: in caso di dubbio, riverificare su Supabase/GitHub.

## Legenda
- ✅ Fatto e verificato
- 🟡 Fatto ma non ancora committato / non ancora verificato in produzione
- ⬜ Non iniziato
- ⚠️ Rischio noto, da sorvegliare

---

## 0. Novità sessione 13/09 (riepilogo)

Una verifica diretta del repo GitHub e di Supabase ha mostrato che **molti
elementi segnati 🟡/⬜ nella sessione del 12/09 erano in realtà già stati
completati** (commit già fatti, migrazioni già lanciate) — l'opposto del
problema di allucinazione incontrato in precedenza, ma stesso principio:
verificare prima di assumere, in entrambe le direzioni. Aggiornato di
conseguenza l'intero documento (sezioni 1, 4, 5).

Inoltre, in questa sessione:
- **Bug reale trovato e corretto**: `sapta_us_close.yml` non passava
  `--force-reprocess` a Modulo B, quindi il workflow post-chiusura USA
  avrebbe saltato tutti i candidati già processati durante il giorno,
  vanificando il suo scopo (rigenerare il segnale sulla barra definitiva).
  Fix committato e pushato.
- **Nuova tabella `capital_state`**: il capitale usato da Modulo E per il
  position sizing non è più una costante hardcoded (`CAPITAL_EUR = 10000`)
  ma un valore letto a runtime da Supabase, impostabile in qualsiasi momento
  dalla dashboard. Permette di testare capitali diversi, registrare
  depositi/prelievi, e in futuro (Fase 7, Modulo G) aggiornarsi
  automaticamente con i P&L realizzati.
- **Dashboard PHP online**: pubblicata su `https://lnx.pujia.it/SAPTA/`
  (nota: cartella con nome tutto maiuscolo sul server — case-sensitive su
  Linux, tenerne conto in eventuali link/documentazione futura). Verificata
  funzionante: legge segnali, capitale, candidati screening da Supabase.
- **Struttura hosting chiarita**: un solo account Aruba "Hosting Basic
  Windows & Linux", un solo account FTP, due motori paralleli. Sito
  personale su `win.pujia.it`/`www.pujia.it` (Windows), progetti (SAPTA e
  futuri: Fruttorto, trasparenza-territoriale) su `lnx.pujia.it/<nome>/`
  (Linux), ognuno in una propria sottocartella. `www.pujia.it` è stato
  ripuntato verso Linux durante la sessione — verificare che questo non
  abbia rotto il sito personale su Windows in una sessione futura, non
  controllato qui.

---

## 0bis. Novità sessione 14/09 (riepilogo)

- **Modulo I (agente IA Gemini)**: risultava già integrato in
  `modulo_b_analysis.py` come `run_ai_agent()`, ma rotto — autenticazione
  `?key=` incompatibile con le chiavi formato `AQ.` (nuovo standard Google
  da settembre 2026), e modello `gemini-2.5-flash` con RPD 20 troppo basso.
  **Corretto**: auth via header `x-goog-api-key`, modello
  `gemini-3.1-flash-lite` (RPD 500). ✅ Codice pronto, non ancora verificato
  con una decisione reale scritta in `ai_agent_decisions` (vedi sotto).
- **Bug `pandas_ta` risolto**: il pacchetto installato è
  `pandas-ta-classic`, si importa come `pandas_ta_classic`, non `pandas_ta`
  — causava `ModuleNotFoundError` e faceva fallire ogni run di Modulo B.
- **Target price**: verificato che `compute_target()` era già implementato
  e collegato (colonna `target_price` già su Supabase) — nessun intervento
  necessario, punto già chiuso.
- **GDELT e modello XGBoost**: non ancora verificati/iniziati in questa
  sessione.
- **Catena A→H1→H2→B ancora da confermare end-to-end**: dopo i fix, sia
  Fast che Slow Pipeline sono andati a buon fine, ma `screening_candidates`
  risultava ancora vuota (zero candidati promossi) — Modulo A scrive
  regolarmente in `prezzi`, quindi il problema (se reale) è in H1/H2, non in
  A. Potrebbe essere normale (mercato calmo) — da confermare con altri cicli
  nella giornata prima di considerarlo un bug.

- **GDELT (14/09)**: integrato in `compute_context_score()` (modulo_h_anomaly.py)
  via DOC 2.0 API (gratis, no chiave), tono medio per paese su 7gg, peso
  `gdelt_tone: 0.15` in `scoring_weights_v1.json` (v2). Committato, **non
  ancora testato con un run reale**.

- **screening_candidates ancora vuota (14/09, verifica completata)**: ipotesi
  iniziale ("H1 richiede min. 8 barre 15m, non ancora accumulate") **smentita**
  — ticker con più storia hanno già 9 barre, sopra soglia. Causa più probabile
  ora: nessun ticker ha superato contemporaneamente le due soglie H1
  (volume_ratio≥3.0 E |price_change|≥1.5%) — comportamento corretto se vero
  (mercato calmo), ma **non confermato** (impossibile leggere i log del
  workflow dalla sandbox). **Confermato con log reale (15/09, 01:02 UTC)**: "0 candidati
  grezzi trovati su 135 ticker" — comportamento corretto, non un bug. A
  mercati chiusi zero anomalie è normale; da riverificare a mercati aperti
  per vedere il comportamento con volatilità reale.
- **Audit esterno (ChatGPT, file `SAPTA_verifica_stato_2026-09-14.md` in
  root)**: confermate/risolte oggi le sue osservazioni su Modulo I e
  screening vuota (parzialmente, vedi sopra). Punti del suo audit **ancora
  del tutto NON iniziati**: backtest/walk-forward completo, paper trading,
  dashboard/frontend completo (nessun file PHP nel repo), modello XGBoost.
  Non affrontati in questa sessione.

- **XGBoost (14-15/09): addestrato, NON pronto per produzione.** Script e
  workflow committati, primo training reale eseguito (split temporale
  2025-01-01, out-of-sample). Risultato: accuracy 44%, di poco sopra il
  livello "predici sempre HOLD" (41.6% della distribuzione test); SELL
  riconosciuto male (recall 0.07). Report completo in
  `XGBOOST_TRAINING_REPORT.md`. Da rivedere (soglie label, feature, bilanciamento
  storico tra ticker) prima di considerarlo un canale utilizzabile.

- **Dashboard (14-15/09): punto 4+5 audit ChatGPT avanzati in parallelo da
  due AI (Claude + ChatGPT), poi riconciliati senza conflitti reali.**
  Aggiunto: `decisions.php` (paper trading, human_decisions con policy
  INSERT/UPDATE), `grafico.php` (storico giornaliero + intraday 15m,
  overlay target/invalidation), colonna target/invalidation in `index.php`,
  fix backend (`target_price` non passava da Modulo B a `signals_filtered`
  — bug reale corretto). ChatGPT ha aggiunto `universo.php` (tutti i ticker
  dell'universo, non solo quelli con segnali) e restyling di `style.css`.
  Verificato live su pujia.it: tutto coerente, nessun lavoro perso. Causa
  di un falso allarme ("vedo solo 3 link"): normale, il link al grafico è
  per-ticker in tabella, non in header. Causa di letture stantie da parte
  di Claude: caching lato Aruba, ora disabilitato dall'utente.
- **Decisione da mantenere (fonte: chatgpt_implementazione.md): broker
  scelto per il futuro trading automatico è Interactive Brokers (IBKR),
  non Alpaca.** Fase 5, solo dopo validazione paper trading completa.

- **Backtest walk-forward (15/09): completato, ultimo punto audit
  ChatGPT.** Modulo F riscritto (era: singola finestra, solo RSI, metriche
  hardcoded a 0.0). Ora: 734 finestre da 6 mesi su 134 ticker,
  rendimento medio +4.69%/finestra, Sharpe 0.56, win rate 94.4%.
  **Caveat da verificare**: mediana 0.00% molto sotto la media suggerisce
  che molte finestre non generano mai un trade (RSI+MACD+BB raramente si
  allineano insieme) — il win rate alto potrebbe basarsi su pochi trade
  reali, non centinaia. **Scomposto (15/09)**: 446/734 finestre (60.8%) senza alcun trade;
  nelle 288 attive, ~1 trade/finestra in media, rendimento medio +14.86%
  quando scatta, ma campione di poche centinaia di trade reali totali —
  incoraggiante ma non statisticamente solido.
  Testato solo il canale rule-based, non IA/XGBoost (storico insufficiente
  per quelli). **Con questo, tutti i 6 punti dell'audit ChatGPT del 14/09
  sono stati affrontati** (non tutti "risolti al 100%", vedi dettagli sopra
  per ciascuno).

- **Verdetto esplicito (15/09): paper trading SÌ pronto per iniziare;
  trading automatico NO, non pronto.** Motivi per l'automatico: campione
  backtest piccolo, ai_agent_decisions mai popolata con dati live (zero
  confronto reale tra i 3 canali), XGBoost debole (44% accuracy), nessuna
  integrazione IBKR nel codice, nessun controllo di rischio testato live.
  Decisione di passare all'automatico da trattare come conversazione
  dedicata separata, non come punto di lista.

## 0ter. Novità sessione 16/09 (riepilogo)

- **Diagnosi H1 chiarita**: dopo un doppio controllo (la prima analisi era
  viziata da un filtro qualità-dato non presente nell'algoritmo reale), **H1
  funziona correttamente**. Al momento del controllo nessun ticker soddisfa
  contemporaneamente `volume_ratio≥3.0` e `price_change≥1.5%`; il quasi-caso
  più vicino (STLAM.MI, -5.01% con volume 3.49x) viene correttamente escluso
  perché la sua ultima barra ha `data_quality_flag='stale'` (mercato di
  Milano già chiuso). `screening_candidates` a zero righe non è quindi un bug,
  solo la conseguenza di soglie che raramente scattano insieme + storico
  intraday ancora corto (8-13 barre/ticker).
- **Rischio di Portafoglio (Sezione 15) e Ranking finale (Sezione 16):
  implementati.** Vedi sezioni 6 e 7 sotto, ora aggiornate da ⬜ a ✅.
- **Dashboard PHP: riscritta completamente (v2).** Nuovo tema chiaro
  coerente su tutte le pagine (prima `universo.php` usava classi CSS
  assenti dal vecchio `style.css` — dashboard incoerente), grafici Chart.js
  con assi/tooltip/area leggibili (prima linee sottili senza indicazioni),
  guida passo-passo al paper trading in `decisions.php`, e nuova funzione
  `spiega_segnale()` (in `helpers.php`) che traduce i punteggi in una
  spiegazione testuale italiana per ogni segnale — risposta alla richiesta
  di "alert spiegati". File committati anche nel repo (cartella
  `dashboard/`, che prima era solo su Aruba senza backup — vedi sezione 9).

## 0quater. Novità sessione 17/09 (riepilogo)

- **Chiarito con l'utente**: nessun sistema può prevedere prima dell'apertura
  quali titoli faranno un preciso +2/+4% quel giorno (limite strutturale dei
  mercati, non di SAPTA — se un metodo lo facesse in modo affidabile,
  smetterebbe di funzionare non appena abbastanza persone lo usassero).
  Ridefinito l'obiettivo realistico insieme all'utente: una shortlist
  qualitativa ragionata stile "nota mattutina di un analista", non una
  previsione validata.
- **Nuovo Modulo Briefing** (`src/modulo_briefing.py`, workflow
  `sapta_briefing.yml`, 06:00 UTC Lun-Ven): per ogni ticker legge
  variazione 1gg/5gg (da `prezzi`), settore, tono GDELT del paese (2
  chiamate cache, non per ticker), earnings entro 1gg; una sola chiamata
  NewsAPI per headline macro del giorno (non per ticker, per non consumare
  la quota free già usata da Modulo B); UNA sola chiamata Gemini con tutto
  il contesto in tabella compatta, che sceglie e motiva le 8 opportunità
  più meritevoli di attenzione. Scrive su nuova tabella `daily_briefing`
  (migrazione applicata). Esplicitamente etichettato ovunque (codice, UI)
  come ipotesi qualitativa non validata da backtest, non una previsione di
  prezzo. Testato in locale con dati/chiamate esterne finte: nessuna eccezione.
- **Nuova Chat AI nella dashboard** (`dashboard/chat.php` + `helpers.php:
  gemini_chat()`/`build_chat_context()`): conversazione con Gemini
  (stessa auth/modello di Modulo I) basata SOLO sul contesto reale (briefing
  di oggi, ultimi segnali, capitale) passato come primo turno della
  conversazione — non inventa prezzi o notizie, e lo dichiara nel prompt di
  sistema. Storia mantenuta in sessione PHP, non persistita su Supabase.
  **Richiede che l'utente inserisca la propria chiave Gemini in
  `dashboard/config.php` (costante `GEMINI_API_KEY`, oggi vuota per non
  esporre segreti nel repo)** — senza chiave la pagina mostra un avviso
  invece di rompersi.
- Nuova pagina `dashboard/briefing.php`: mostra la shortlist del giorno con
  lo stesso disclaimer, link ai grafici, e rimando alla Chat AI.
- **Ricevuto dall'utente un documento unificato (ChatGPT, "SAPTA v6")** con
  audit + critica architetturale alla Chat AI + roadmap. Diagnosi condivisa:
  la Chat AI era troppo "passiva" (rispondeva solo su un contesto fisso
  pre-caricato). Sequenza concordata: prima consolidare/validare quanto
  esiste, **in parallelo** trasformare la Chat AI (Fase 2), poi eventuale
  AI Analyst Team multi-agente (Fase 3+, non ancora iniziata - complessità
  prematura su una base non ancora validata).
- **Fase 2 completata in questa sessione**: `chat.php`/`helpers.php`
  riscritti con vero **tool layer** (function calling Gemini) — 4 funzioni
  (`get_universe_movers`, `get_ticker_detail`, `get_screening_activity_today`,
  `get_sector_peers`) che eseguono query reali su Supabase on-demand,
  invece di un contesto fisso caricato una volta. Eliminata la frase
  "non dispongo di analisi previsionali" dal comportamento atteso, sostituita
  da: spiega il limite strutturale in una frase, poi usa comunque i tool per
  un'analisi sistematica. Testato in locale (tutte le funzioni tool con dati
  finti): nessun warning/errore.

## 0quinquies. Novità sessione 18/09 (riepilogo)

- **Fix grafici**: Chart.js era caricato da CDN esterno (cdnjs.cloudflare.com),
  probabilmente bloccato da ISP italiani o dal browser dell'utente (grafici
  completamente vuoti su ogni titolo, confermato dall'utente in produzione).
  Reso self-hosted: `dashboard/assets/chart.umd.min.js` (scaricato via npm,
  minificato con terser, ~200KB), nessuna dipendenza di rete esterna residua.
  Aggiunto anche un avviso visibile se la libreria non si carica, invece di
  una pagina bianca silenziosa.
- **Nuovo Modulo AI Watch** (`src/modulo_ai_watch.py`), agganciato come step
  aggiuntivo nel workflow `sapta_fast.yml` (stesso schedule di H1: ogni 15
  minuti, 9-17 UTC Lun-Ven — nessuna schedulazione/costo nuovo). Risponde
  alla richiesta esplicita dell'utente: H1 scarta tutto ciò che non supera
  ENTRAMBE le soglie rigide (volume≥3x E prezzo≥1.5%); questo modulo calcola
  le stesse metriche per OGNI ticker con dati sufficienti (stessa regola
  H1_MIN_BARS_FOR_BASELINE=8 e scarto se ultima barra non 'ok') e lascia a
  Gemini il giudizio qualitativo su cosa merita attenzione anche sotto
  soglia. Un solo alert per ticker al giorno (unique index su `ai_hypotheses`
  ticker+data) per evitare spam sullo stesso movimento. Canali di notifica,
  entrambi opzionali/fail-open: **Telegram** (bot API) ed **Email** (SMTP) —
  richiedono che l'utente aggiunga i relativi secret GitHub
  (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `SMTP_HOST`, `SMTP_PORT`,
  `SMTP_USER`, `SMTP_PASSWORD`, `ALERT_EMAIL_TO`) — senza, il modulo salta
  semplicemente l'invio, non blocca la pipeline. Aggiunta anche una sezione
  "Ipotesi IA di oggi" in `dashboard/index.php` per vedere le stesse ipotesi
  anche senza aspettare l'alert push. Testato in locale (calcolo metriche
  con esclusioni corrette per barre insufficienti/dato stale, dedup,
  formattazione messaggio): nessuna eccezione. Il loop reale con Gemini/
  Telegram/SMTP live non è testabile senza credenziali - da verificare al
  primo giorno di mercato aperto con i secret configurati.

## 0sexies. Novità sessione 18/09 (parte 2 - riepilogo)

- **Grafici**: aggiunti trend mensile (30gg) e trend settimanale (ultimi 5
  giorni di mercato, dettaglio 15m) in `grafico.php` - ora 4 grafici totali
  insieme a storico 120gg e intraday sessione corrente (quest'ultimo ora
  filtrato per mostrare solo l'ultima sessione, non un mix di più giorni).
  Aggiunta bandiera mercato (🇺🇸/🇮🇹 - l'universo copre solo USA e Milano,
  nessun titolo di Londra) e indicatore aperto/chiuso indicativo. Aggiunto
  filtro "Solo USA"/"Solo Italia" in `universo.php`.

- **[CRITICO] Trovata e risolta la causa radice di gran parte dei problemi
  di dati scarsi visti nelle sessioni precedenti**: il cron interno di
  GitHub Actions (`*/15 9-17 * * 1-5` in `sapta_fast.yml`) non veniva quasi
  mai onorato - verificato che negli ultimi giorni il workflow girava solo
  1-2 volte al giorno invece delle ~33 attese. È un limite noto e
  documentato di GitHub Actions: i cron molto frequenti (ogni 15 min)
  possono essere ritardati o saltati, specialmente su repository a bassa
  attività. Questo spiega retroattivamente: dati intraday sempre scarsi,
  `screening_candidates` quasi sempre vuota, grafico 15 min che mostrava
  solo apertura/chiusura del giorno prima.
  **Fix**: creato un token GitHub fine-grained (solo repo SAPTA, permesso
  Actions: Read and write; rinnovato l'11/12/2026, scadenza 2027-03-11:
  da rinnovare entro inizio marzo 2027 e aggiornare l'header Authorization in
  tutti i job di cron-job.org - GitHub avvisa via email prima della scadenza) e un cronjob esterno su **cron-job.org** che ogni
  15 minuti (9:00-22:00 UTC Lun-Ven, finestra estesa per coprire sia
  l'apertura di Milano che la chiusura di Wall Street) chiama
  `POST /repos/AlexPj72/SAPTA/actions/workflows/sapta_fast.yml/dispatches`
  per forzare l'esecuzione dall'esterno invece di affidarsi al cron interno.
  Verificato funzionante (risposta 204) e confermato dall'utente in serata:
  il grafico intraday ora si popola correttamente con dati della sessione
  reale. **Dipendenza nuova da tenere a mente**: la pipeline "fast" ora
  dipende da un servizio esterno (cron-job.org) e da un token con scadenza
  a 90 giorni - se il token scade senza essere rinnovato, la pipeline torna
  silenziosamente al comportamento sporadico del cron interno di GitHub
  (che resta comunque presente come schedule di backup in `sapta_fast.yml`,
  solo inaffidabile in frequenza).

- **Modulo AI Watch confermato funzionante in produzione**: primo alert
  email reale ricevuto con 5 ipotesi su titoli italiani (DIA.MI, BC.MI,
  IRE.MI, PST.MI, MONC.MI). Telegram inizialmente silente, poi confermato
  funzionante dall'utente.

- **Prossimo passo suggerito**: iniziare a registrare vere decisioni di
  paper trading (`decisions.php`) nei prossimi giorni di mercato, ora che
  il flusso dati è finalmente regolare - punto di partenza concreto per la
  validazione più volte indicata come priorità nei documenti di progetto.

## 0septies. Novità sessione 19/09 (riepilogo) — Punto 1: verifica automatica esiti

- **Contesto**: l'utente ha ricevuto da ChatGPT un'analisi manuale delle
  mail AI Watch del 18/09, confrontando ogni alert con la chiusura reale
  (fonte: stockanalysis.com). Conclusione condivisa: la combinazione
  prezzo+volume (5ª mail: NFLX, AMD, ADI, PEP, CRWD, NOW, SNOW) era quella
  con la conferma più solida - esattamente i casi che dal fix del 18/09
  sera vengono ormai esclusi da AI Watch e dirottati alla pipeline H1/H2
  vera (non più mescolati nei WATCH).
- **Nuovo Modulo EOD Verify** (`src/modulo_eod_verify.py`), agganciato come
  step aggiuntivo nel workflow `sapta_us_close.yml` (21:30 UTC, dopo la
  chiusura sia di Milano che di Wall Street - nessun workflow/schedule
  nuovo). Per ogni ipotesi AI Watch della giornata: confronta il prezzo al
  momento dell'alert (`entry_price`, nuovo campo salvato da
  `modulo_ai_watch.py`) con la chiusura reale, calcola se la direzione
  originale ha tenuto (`eod_direction_held`) e aggrega un riepilogo
  giornaliero per tipo di anomalia (prezzo/volume/debole) sulla nuova
  tabella `ai_watch_daily_stats`. Automatizza esattamente il controllo che
  ChatGPT ha fatto a mano - con il vantaggio di usare l'orario esatto di
  ogni alert invece di stimare da chiusure giornaliere.
  **Scopo dichiarato**: costruire nel tempo i dati reali per calibrare le
  soglie di conferma di AI Watch (oggi placeholder 60%/30%, dichiarati tali
  fin dall'inizio), invece di continuare a stimarle a occhio.
- **Dashboard**: nuovo KPI "Affidabilità AI Watch" in `index.php` (% di
  ipotesi che hanno tenuto la direzione, ultima giornata disponibile) e
  nuova colonna "Esito EOD" nella tabella Ipotesi IA (tenuta/invertita +
  variazione di chiusura).
- Testato in locale (3 casi: direzione confermata, invertita, ipotesi senza
  entry_price correttamente saltata): nessuna eccezione.
- **Prossimi punti concordati con l'utente, uno alla volta**: (1) fatto
  qui sopra; (2) vista unica "Da valutare oggi" + pagina di decisione
  guidata per singolo titolo; (3) cruscotto paper trading con curva P&L nel
  tempo; (4) filtro mercato/settore (rimandato, più corposo).

## 0octies. Novità sessione 19/09 (parte 2) — Punto 2: vista guidata

- **Nuova pagina `dashboard/today.php` ("Da valutare oggi")**: raccoglie in
  un'unica lista, ordinata per orario, sia i segnali operativi reali
  (Modulo E, `signals_filtered` di oggi) sia le ipotesi AI Watch appena
  confermate (`ai_hypotheses.status='confermato'` di oggi) - nient'altro,
  per non ricreare il rumore delle mail con 25 titoli equivalenti. Ogni
  riga ha un solo pulsante "Valuta →".
- **Nuova pagina `dashboard/valuta.php` (decisione guidata per singolo
  titolo)**: in sequenza - grafico (storico 60gg + sessione di oggi, ridotto
  rispetto a `grafico.php` per restare leggero, con link al grafico
  completo), perché è stato segnalato (`spiega_segnale()` se è un segnale
  reale, motivazione + stato di conferma se è un'ipotesi), rischio di
  portafoglio se già calcolato (altrimenti dichiara esplicitamente che non
  è stato calcolato, per non lasciar intendere una copertura che non c'è),
  form di registrazione decisione che invia direttamente a `decisions.php`
  (riusa la logica già esistente, nessuna duplicazione).
- **Refactor**: estratte le funzioni Chart.js condivise (`buildChart`,
  `sparseTicks`, `eurTick`, `showChartErrors`) in `dashboard/assets/charts.js`,
  riusato sia da `grafico.php` che da `valuta.php` - during l'estrazione
  corretto anche un bug potenziale (accesso a `Chart.defaults` senza guardia,
  che avrebbe rotto la definizione delle funzioni successive se Chart.js
  non fosse disponibile).
- Nuova voce di navigazione "🎯 Da valutare" (today.php), aggiunta subito
  dopo Dashboard in tutte le pagine.
- Testato in locale (today.php con mix segnali/ipotesi, valuta.php con
  segnale/con sola ipotesi/senza nulla/senza ticker): un warning trovato e
  corretto (`checked_count` non garantito), tutto il resto pulito.
- **Prossimi punti**: (3) cruscotto paper trading con curva P&L nel tempo;
  (4) filtro mercato/settore (rimandato, più corposo).

## 0nonies. Novità sessione 19/09 (parte 3) — Punto 3: cruscotto paper trading nel tempo

- **`dashboard/decisions.php`**: aggiunta sezione "Andamento nel tempo" con
  due grafici (riusano `assets/charts.js`) - **curva P&L cumulato** e
  **win rate cumulato**, un punto per ogni posizione chiusa in ordine
  cronologico, su tutto lo storico (non solo le ultime 15). Compare solo
  da almeno 2 posizioni chiuse.
- **Fix bug minore**: i KPI in alto (P&L totale, win rate) erano calcolati
  solo sulle ultime 15 posizioni chiuse invece che sul vero totale storico
  - corretto contestualmente, ora `pnl_totale`/`win_count`/`n_closed` usano
  tutto lo storico (`human_decisions`, fino a 500 righe).
- **`assets/charts.js`**: `buildChart()` ora accetta un parametro opzionale
  `unit` (`'eur'` di default, retrocompatibile, o `'pct'`) per formattare
  correttamente assi/tooltip di grafici percentuali come il win rate,
  invece di forzare tutto in €.
- Testato in locale con 3 posizioni chiuse su giorni diversi: curva P&L
  (10 → 5 → 13) e win rate (100% → 50% → 66.7%) calcolati correttamente,
  KPI in alto coerenti con l'intero storico. Nessun warning.
- **Prossimo punto**: (4) filtro mercato/settore - ultimo dei 4 concordati,
  più corposo, richiede una fonte dati nuova (indice di mercato tipo
  SPY/FTSE MIB) non ancora presente nello stack.

## 0decies. Novità sessione 19/09 (parte 4) — Punto 4: filtro mercato/settore

- **Correzione a quanto detto in precedenza**: la parte "settore" NON
  richiede una fonte dati nuova - si calcola aggregando i dati che già
  abbiamo (media della variazione odierna degli altri titoli dello stesso
  settore). Serve una fonte dati nuova solo per il mercato generale.
- **`src/modulo_a_ingestion.py`**: aggiunta ingestione di 2 indici di
  riferimento (`INDEX_TICKERS = ['^GSPC', 'FTSEMIB.MI']` - S&P 500, FTSE
  MIB), scritti in `prezzi` come ticker normali ma esclusi da `TICKERS`
  (quindi mai coinvolti in H1/H2/screening). Simboli Yahoo Finance standard
  - **da verificare nei log al primo run reale**: se uno dei due risulta
  vuoto, il simbolo va corretto.
- **Nuovo `src/market_context.py`**: `get_market_direction()` (variazione
  giornaliera S&P 500/FTSE MIB) e `get_sector_strength()` (media della
  variazione degli ALTRI titoli dello stesso settore, ticker stesso
  escluso). Entrambe fail-open.
- **`src/modulo_ai_watch.py`**: il prompt Gemini ora include il contesto di
  mercato e di settore per ogni ticker - un movimento IN CONTROTENDENZA
  rispetto al mercato generale o molto più forte della media del proprio
  settore viene esplicitamente segnalato come meritevole di più attenzione
  (risposta diretta all'osservazione dell'utente su NFLX/VZ e sulla
  giornata mista del 18/09).
- **Dashboard**: banner "Contesto di mercato oggi" in `today.php`
  (S&P 500/FTSE MIB), e in `valuta.php` un confronto esplicito
  "in linea con il mercato" / "⚠️ in controtendenza" per il titolo in
  esame. Stessa logica di calcolo duplicata in PHP
  (`get_market_direction_dashboard()` in `helpers.php`) perché legge dalla
  stessa tabella `prezzi`, non serve condividere codice tra Python e PHP.
- Testato: `get_market_direction()` (Python) e la sua controparte PHP
  verificate con mock dedicati e precisi (+0.5% USA, -0.33% Italia,
  calcolo esatto); `get_sector_strength()` verificata esclude
  correttamente il ticker stesso dalla media (bug trovato e corretto
  durante lo sviluppo: la prima versione lo includeva, contraddicendo la
  propria docstring).
- **Con questo si chiudono tutti e 4 i punti concordati con l'utente il
  19/09** a partire dall'analisi ChatGPT sulle mail del 18/09.

## 0undecies. Novità sessione 20/09 — Regola sperimentale (non operativa)

- **Contesto**: l'utente ha ricevuto da ChatGPT una proposta di regola
  aggiuntiva (volume relativo, prezzo, forza di settore, MA20, conferma
  alla seduta successiva), con un'osservazione chiave: 4 alert AI Watch
  reali del 20/09 (STM +4.76%, STLAM -4.47%, ENEL -2.24%, PRY +2.99%)
  avevano tutti volume relativo sotto 0.15x - la regola li avrebbe
  scartati tutti, suggerendo che movimenti di prezzo senza vero volume
  siano probabilmente rumore.
- **Decisione esplicita presa con l'utente**: la regola resta
  **completamente separata e non operativa**. Gerarchia INVARIATA -
  AI Watch e H1 (3.0x/1.5%) non toccati in alcun modo. La regola serve
  solo a rispondere, con dati reali accumulati nel tempo: "avrebbe
  filtrato meglio i falsi segnali?" - non "dice di entrare". La feature
  MA20 è dichiarata esplicitamente sperimentale, da validare prima di
  darle peso.
- **Nuovo `src/modulo_experimental_rule.py`**, agganciato allo stesso
  workflow di EOD Verify (`sapta_us_close`, 21:30 UTC, dopo EOD Verify).
  Regola: volume<0.7x → `no_signal_low_volume` (filtro duro); volume
  0.7-1.5x → `watch_low_volume`; volume≥1.5x + prezzo≥±2% + sovra/
  sottoperformance di settore + sopra/sotto MA20 → `candidate_long`/
  `candidate_short` (unici casi con conferma T+1 tracciata); altrimenti
  `watch_high_volume_no_direction`. Nuove tabelle
  `experimental_rule_candidates` (dettaglio candidati + esito conferma) e
  `experimental_rule_daily_stats` (conteggi giornalieri per classificazione,
  su tutto l'universo).
- **Dashboard**: nuova sezione in `index.php` ("🧪 Regola sperimentale (NON
  operativa)", sfondo viola per distinguerla visivamente da tutto il resto),
  con conteggi dell'ultimo giorno, % di candidati confermati a T+1 su tutto
  lo storico, e tabella degli ultimi 10 candidati con esito.
- Testato in locale: i 4 titoli reali citati dall'utente classificati
  correttamente come `no_signal_low_volume`; un candidato genuino (volume
  1.8x, +3%, sopra MA20) classificato `candidate_long`; casi short e
  no-direzione verificati; ciclo di conferma T+1 verificato (long
  confermato/smentito in base al confronto di chiusura). Nessun warning.
- **Prossimo passo** (non ancora fatto, va programmato per fra qualche
  settimana quando c'è storico sufficiente): confronto quantitativo tra
  questa regola e H1/AI Watch sui dati reali accumulati, prima di
  considerare qualunque cambiamento alla pipeline operativa.

## 0duodecies. Novità sessione 24/09 — Audit 21-22/09: 3 cause radice chiuse

- **Contesto**: l'utente ha portato un audit trasversale delle pagine
  pubbliche (dashboard, radar anomalie, pagina titolo BC.MI) datato
  21-22/09, che segnalava: pipeline con 0 opportunità/segnali attivi
  nonostante candidati promossi; valori H1/Anomaly apparentemente
  incoerenti sullo stesso ticker (es. ISRG); caso completo BC
  (`promosso_a_B` ma "ultimo segnale: —"); "Chart.js non disponibile" su
  più pagine; refuso "1 ricontrolli". Verificato con repo GitHub clonato
  + query dirette su Supabase (non sui soli documenti statici).
- **Causa radice 2 (la più importante) - `src/modulo_b_analysis.py`**:
  confermato su Supabase che negli ultimi 7gg **154 candidati promossi a
  B**, **78 processati** (`b_processed_at` valorizzato) nelle ultime 48h,
  **zero righe scritte in `signals_raw`** (ferma all'11/09) e zero in
  `scartato_deterioramento` - cioè il 100% falliva dentro
  `calculate_technical_indicators()`. Causa: la funzione chiamava
  `yf.download()` **una volta per ticker, in sequenza, senza pausa**
  (fino a ~90 chiamate consecutive a run) - quasi certamente bloccata dal
  rate-limit di Yahoo Finance sugli IP datacenter dei runner GitHub
  Actions. Modulo A e `load_historical_data.py` non avevano mai avuto
  questo problema perché scaricano già a batch. Fix: nuova
  `fetch_daily_batch()` che scarica tutti i candidati del run in blocchi
  da 20 ticker (stesso pattern di `load_historical_data.py`, sleep 2s tra
  blocchi) prima del loop, poi `calculate_technical_indicators(ticker,
  daily_df)` riusa il dato già scaricato invece di richiamare yfinance.
  Non cambia nessuna soglia/logica di scoring.
- **Causa radice 3 - `src/modulo_h_anomaly.py`**: H1 (ogni 15 min)
  inseriva un **nuovo** record `screening_candidates` per un ticker ogni
  volta che ricompariva sopra soglia nello stesso giorno, invece di
  aggiornare quello già aperto. H2 poi ricalcolava `anomaly_score` sulle
  barre più recenti per ciascuna riga duplicata - da cui righe "gemelle"
  con `h1_score` diverso (calcolato in istanti diversi) ma
  `anomaly_score` identico, lette nell'audit come un'incoerenza tra le
  due metriche (non lo erano: stessa formula, istanti diversi). Effetto
  collaterale: lo stesso ticker poteva finire `promosso_a_B` più volte
  nello stesso giorno. Fix: nuova `get_tickers_already_candidate_today()`
  - H1 salta un ticker che ha già un candidato aperto oggi
  (`h1_candidate` o `promosso_a_B`).
- **Bug dashboard - `dashboard/grafico.php`**: conteneva ancora una copia
  locale completa di `eurTick`/`sparseTicks`/`buildChart`, duplicato mai
  rimosso dal refactor del 19/09 che le aveva estratte in
  `assets/charts.js` per riuso. A differenza della versione in
  `charts.js`, la copia locale non aveva la guardia `typeof Chart !==
  'undefined'` sulle righe `Chart.defaults` - se Chart.js non si
  caricava, l'avviso "Chart.js non disponibile" veniva mostrato
  correttamente ma l'esecuzione dello script proseguiva comunque fino a
  un `ReferenceError` sulle righe non guardate. Rimossa la copia locale,
  la pagina usa solo le funzioni condivise di `charts.js`.
- **Refuso singolare/plurale**: "N ricontrolli" mostrava sempre il
  plurale anche per N=1. Nuovo helper `plural_it()` in `helpers.php`,
  applicato in `today.php` e `valuta.php`.
- **Pulizia repo**: rimossi alcuni `.pyc` committati per errore,
  aggiunto `.gitignore` per `__pycache__/`.
- Tutte le modifiche committate e pushate su GitHub (nessuna soglia di
  scoring toccata). **Da verificare al prossimo run reale** (prossimo
  ciclo `sapta_slow`): che `signals_raw` ricominci finalmente a
  popolarsi. Se il rate-limit Yahoo dovesse persistere anche a batch,
  il prossimo passo sarebbe valutare una libreria/fonte dati alternativa
  per i dati giornalieri in Modulo B (non ancora necessario, da provare
  prima con questo fix).

## 1. Database (Supabase)

| Elemento | Stato | Note |
|---|---|---|
| `prezzi.interval` (NOT NULL, check '15m'/'1d') | ✅ | Verificato via `pg_constraint` (sessione 12/09) |
| `prezzi.data_quality_flag` | ✅ | Check allargato a `ok/stale/zero_volume/split/dividend/halt/feed_error` |
| `prezzi` unique `(ticker, interval, timestamp, source)` | ✅ | Coerente con l'upsert di Modulo A |
| `ticker_sectors` (tabella + popolata) | ✅ | 128 righe. 1 ticker (`BPSO.MI`) senza sector/industry (limite yfinance) |
| `screening_candidates` (tabella) | ✅ | Schema confermato |
| `screening_candidates` popolata | ⬜ | Ancora vuota al 12/09 (mercato chiuso, atteso). **Da riverificare lunedì 14/09 con mercato aperto** |
| Indici `screening_candidates(ticker,timestamp)` e `(status)` | ✅ | **Verificato via query diretta in questa sessione**: entrambi esistono (con una piccola ridondanza — due indici quasi identici su ticker+timestamp, innocuo, non prioritario da pulire) |
| `scoring_weights_v1.json` | ✅ | **Verificato nel repo**: `src/scoring_weights_v1.json` esiste |
| `signals_raw` — nuove colonne (`opportunity_type`, `confidence_level`, `confidence_multiplier`, `invalidation_price`, `invalidation_reason`, `has_upcoming_earnings`, `screening_candidate_id`) | ✅ | **Verificato via query diretta**: tutte le colonne esistono già |
| `screening_candidates.b_processed_at` | ✅ | **Verificato via query diretta**: colonna esiste |
| **[NUOVO 13/09]** `capital_state` (tabella) | ✅ | Creata in questa sessione. Append-only: ogni riga è un cambiamento di capitale (`change_type`: manual_set / deposit / withdrawal / realized_pnl-futuro). RLS: lettura pubblica, insert pubblico (stesso pattern di `human_decisions`, pensato per scrittura da dashboard PHP con anon key). Valore iniziale: €1.000 (placeholder) |

## 2. Modulo A (Ingestion)

| Elemento | Stato | Note |
|---|---|---|
| Legge `universe.py` (128 ticker) invece di `config.TICKERS` | ✅ | |
| Scrive `interval='15m'` esplicito | ✅ | |
| Calcola `data_quality_flag` (`stale`/`zero_volume`) | ✅ | Controllo leggero |
| Controllo split/dividendo/halt reale (Sezione 4.2 completa) | ⬜ | Non ancora implementato, dichiarato esplicitamente nel codice |

## 3. Modulo H (Anomaly Radar — H1/H2)

| Elemento | Stato | Note |
|---|---|---|
| Riscrittura H1+H2, workflow aggiornati | ✅ | Invariato dal 12/09 |
| Test reale H1 (workflow_dispatch, mercato chiuso) | ✅ | 0 righe attese, comportamento corretto |
| **Test reale H2 con mercato aperto** | ⬜ | **Prossimo banco di prova: lunedì 14/09**, primo run reale su ~150 ticker |
| Context score: `momentum` e `sector_relative` | ⬜ | Esclusi per ora, dichiarato nel codice |
| Misurazione durata reale job "slow" dopo H2 | ⬜ | Da fare nelle prime 2 settimane dopo il primo run reale |

## 4. Modulo B (Analysis)

| Elemento | Stato | Note |
|---|---|---|
| Legge da `screening_candidates` (status='promosso_a_B') | ✅ | **Corretto rispetto al 12/09**: verificato nel codice del repo, non più "da caricare" |
| Calendario eventi (earnings via yfinance) | ✅ | Presente nel codice, non ancora testato con mercato aperto |
| Verdetto con confidenza esplicita + mappatura a moltiplicatore | ✅ | Presente, legge da `scoring_weights_v1.json`. Euristica non calibrata (v5.1.1 §28 alert 4) |
| Condizione di invalidazione esplicita (`invalidation_price`) | ✅ | Presente nel codice |
| Classificazione tipologia opportunità (incl. 8.4 deterioramento) | ✅ | Presente nel codice |
| News livello 2 (HuggingFace/FinBERT) | ✅ | Invariato dalla v3.1 |
| **[FIX 13/09]** `sapta_us_close.yml` passa `--force-reprocess` | ✅ | **Bug reale trovato e corretto in questa sessione**: mancava, il workflow avrebbe saltato i candidati già processati durante il ciclo slow |
| Decisione: 6 ticker "core" bypassano H1/H2? | ✅ | Deciso: NO, nessuna azione richiesta |

## 5. Modulo E (Cost Filter)

| Elemento | Stato | Note |
|---|---|---|
| Legge settore da `ticker_sectors` invece di `SECTOR_MAP` hardcoded | ✅ | **Corretto rispetto al 12/09**: verificato nel codice, già implementato |
| Slippage per fascia di liquidità (valori default Sezione 12) | ✅ | Verificato nel codice |
| Nuova formula position sizing (basata su `invalidation_price`) | ✅ | Verificato nel codice, sostituisce integralmente la vecchia formula ATR-based |
| **[NUOVO 13/09]** Capitale letto da `capital_state` invece di costante hardcoded | ✅ | `CAPITAL_EUR = 10000` rimossa, sostituita da `get_current_capital()` con fallback fail-open a €1.000 se la tabella è vuota/irraggiungibile. Letto una volta per run, passato esplicitamente a `calculate_position_size()` |
| `CAPITAL_EUR` come valore — nota di decisione | ⚠️ | Il valore operativo ora si imposta dalla dashboard (`capital.php`), non nel codice. **Da decidere**: quale capitale usare per il paper trading di Fase 7 (spec parla di ~1.000€, il placeholder in `capital_state` è €1.000) |

## 6. Rischio di portafoglio (Sezione 15) — nuovo controllo

| Elemento | Stato | Note |
|---|---|---|
| Concentrazione settoriale tra candidati sopravvissuti a E | ✅ | Esisteva già (v5.1.1, `check_sector_concentration`, max 2 posizioni/settore su 10gg) — soddisfa anche la correlazione approssimata, come permesso esplicitamente dalla spec |
| Correlazione approssimata (settore/mercato) | ✅ | Vedi sopra: coperta dalla stessa funzione, non serve un modello a parte in questa fase |
| Esposizione totale stimata | ✅ | **[NUOVO 16/09]** `check_portfolio_exposure()` in `modulo_e_cost_filter.py`: somma le posizioni BUY approvate + la nuova candidata, declassa a HOLD oltre il 60% del capitale (`MAX_PORTFOLIO_EXPOSURE_PERCENT`, placeholder non calibrato). Nuove colonne `signals_filtered.sector_concentration_count` e `.portfolio_exposure_pct` |

## 7. Ranking finale (Sezione 16)

| Elemento | Stato | Note |
|---|---|---|
| Formula combinata | ✅ | **[NUOVO 16/09]** `compute_final_rank_score()` in `modulo_e_cost_filter.py`: score 0-100 da anomaly_score + context_score + confidence_multiplier + rendimento netto + qualità dato - penalità di rischio. Pesi in `scoring_weights_v1.json` v3 (`ranking_weights`) — **PLACEHOLDER non calibrati**, stesso principio di `context_weights`: da validare col backtest walk-forward prima di dare peso operativo al ranking. Nuova colonna `signals_filtered.final_rank_score`. **Non ancora testato con un segnale reale** — serve un BUY/SELL vero da Modulo B (fermo dall'11/09) |

## 8. Storico e Backtest (Sezioni 21-22)

| Elemento | Stato | Note |
|---|---|---|
| Storico base 2 anni, tutto l'universo | ✅ | **Fatto in questa sessione**: 134/135 ticker, 67.278 righe, copertura 2024-09-11 → oggi. Manca solo `BPSO.MI` (stesso ticker già noto senza sector/industry via yfinance — limitazione nota, non bloccante) |
| Storico esteso 5-6 anni, 15-20 ticker per stress test | ✅ | **Fatto in questa sessione**: 18 ticker (mix LIQ_HIGH/MEDIUM/LOW, settori diversi, incluso l'unico LIQ_LOW disponibile `AVIO.MI`), storico dal 2019-06-03 — copre sia marzo 2020 sia il bear market 2022. Script: `src/load_historical_data.py`, workflow one-off `load_historical.yml` |
| Backtest walk-forward | ✅ | **Completato 15/09** (vedi sezione 0bis e `BACKTEST_WALKFORWARD_REPORT.md`): 734 finestre/6 mesi su 134 ticker, rendimento medio +4.69%/finestra, Sharpe 0.56, win rate 94.4% — ma 60.8% delle finestre senza alcun trade e solo canale rule-based testato (non XGBoost/IA). Campione ancora piccolo, non validante da solo per il ranking (punto 7) |
| Stress test marzo 2020 / bear 2022 | ⬜ | Dati disponibili dal 13/09, backtest dedicato su questi periodi non ancora eseguito separatamente |

## 9. Dashboard PHP (Aruba)

| Elemento | Stato | Note |
|---|---|---|
| Hosting chiarito e strutturato | ✅ | Un account Aruba "Windows & Linux", FTP unico, motore Linux dedicato ai progetti (`lnx.pujia.it/<progetto>/`), motore Windows al sito personale |
| `index.php`, `config.php`, `signals.php`, `anomalies.php`, `capital.php`, `assets/style.css` | ✅ | Creati e pubblicati su `https://lnx.pujia.it/SAPTA/` (nota maiuscole, vedi sezione 0). Verificati funzionanti: leggono segnali, capitale, candidati da Supabase |
| `anomalies.php` aggiornata per leggere `screening_candidates` invece della vecchia tabella `anomalies` | ✅ | Fatto contestualmente alla creazione (non serviva più un fix separato, la tabella legacy non viene nemmeno referenziata nel nuovo codice) |
| `capital.php` — gestione capitale con storico | ✅ | Form di aggiornamento + tabella storico, scrive su `capital_state` via anon key (stesso pattern di sicurezza già accettato per `human_decisions`: anon key resta lato server PHP) |
| Badge fuorviante "HOLD → APPROVATO" in `index.php` | ✅ | Fix sessione 13/09: badge "APPROVATO/DECLASSATO" compare solo per BUY/SELL; HOLD genuino mostra "— nessuna azione" |
| **[NUOVO 16/09] Restyling completo v2** | ✅ | Tema chiaro unico e coerente (Inter, card, badge, KPI), `grafico.php` riscritto con Chart.js leggibile (assi €, gridline, tooltip, area fill, target/stop annotati), `decisions.php` trasformato in guida passo-passo al paper trading, nuovo `helpers.php` condiviso con `spiega_segnale()` (spiegazione testuale di ogni segnale — confidenza, contesto/GDELT, news, rischio di portafoglio). Testato in locale con dati finti (php -l + server PHP, dati pieni e vuoti): nessun errore |
| File PHP nel repo GitHub | ✅ | **Risolto 16/09**: cartella `dashboard/` nel repo ora allineata alla versione v2 deployata su Aruba (backup automatico via commit, non serve più gestire solo da File Manager). Il deploy resta comunque manuale: caricare i file su Aruba dopo ogni commit, non c'è ancora un deploy automatico dal repo |

## 11. Pezzi mancanti/persi da recuperare (decisione sessione 13/09)

L'utente ha richiesto di completare SAPTA secondo la filosofia originale delle
spec precedenti (v3/v4), recuperando pezzi persi nel passaggio a v5.1.1.
Ordine di lavoro concordato (**tutti e 4, in quest'ordine**):

| # | Attività | Stato | Note |
|---|---|---|---|
| 1 | **Target price (take-profit)** | ⬜ | Mai esistito in nessuna versione. Oggi esiste solo `invalidation_price` (stop). Serve un livello simmetrico esplicito (es. ATR-based o rapporto rischio/rendimento minimo 1:2) in Modulo B, accanto a `invalidation_price` in `signals_raw`. Priorità 1: veloce, sblocca segnali "operativi" completi (entry+stop+target) |
| 2 | **Modulo I (agente IA di ragionamento)** | ⬜ | Previsto in `SAPTA_v4.md` §3 come TERZO CANALE di confronto per la Fase 7 (Umano vs Macchina vs IA), non come sostituto di Modulo B. Riceve dati grezzi post-H2 (non filtrati da E) e produce BUY/SELL/HOLD + confidenza + motivazione testuale via LLM gratuito (Groq Llama 3.3 70B o Gemini 1.5 Flash). L'utente lo vuole ora, non in Fase 7 — spostato in avanti rispetto alla sequenza originale su richiesta esplicita. **Chiarito esplicitamente con l'utente**: non fa proiezioni di prezzo, fa lo stesso tipo di verdetto di Modulo B con ragionamento LLM invece di regole fisse |
| 3 | **Modello XGBoost** | ⬜ | Previsto fin da v2/v3 ("Fase 4: ML e Segnali"), mai realizzato — Modulo B usa tuttora una formula a punteggio manuale (RSI/MACD/Bollinger/sentiment con pesi fissi +1/+2/-1/-2). Ora possibile addestrarlo per davvero: lo storico necessario è stato caricato in questa sessione (punto 8, sopra). Va validato fuori campione, stesso principio del backtest walk-forward già previsto in Sezione 22 |
| 4 | **GDELT (rischio geopolitico)** | ⬜ | Presente esplicitamente in `SAPTA_v3.md`/`SAPTA_v4.md` §5.B ("GDELT per il risk score geopolitico di fondo, Goldstein Scale"), sparito senza spiegazione nel passaggio a v5.1.1 (v5.1.1 non lo menziona né lo rimuove esplicitamente — omissione silenziosa, non decisione dichiarata). Da reintegrare come fattore aggiuntivo nel `context_score` di H2 |

**Decisione esplicita sulla sequenza rispetto al test di domani (14/09):** non ancora
presa esplicitamente dall'utente in chiusura di sessione — la domanda posta era
se toccare Modulo B/H prima o dopo il test di domani mattina con mercato aperto.
**Da confermare alla ripresa**, prima di iniziare il punto 1 (target price, che
tocca `modulo_b_analysis.py`).

**Nota su aspettativa chiarita in questa sessione:** l'utente si aspettava
"proiezioni/premonizioni" sull'andamento futuro del prezzo (una curva prevista).
Chiarito esplicitamente che questo non è mai stato nel design di SAPTA in nessuna
versione, e non è in programma: il sistema classifica anomalie presenti con un
rendimento atteso stimato, non traccia percorsi di prezzo futuri. I punti 1-4
sopra sono la risposta concreta al bisogno reale dietro la richiesta ("come faccio
a sapere quando comprare/vendere, con che limiti"), non un'estensione verso la
previsione grafica.

---

Vedi `SAPTA_v5_1_1_Corretto.md` Sezione 28 per il testo completo:
1. Affidabilità feed RSS Google News — da monitorare
2. Modello di correlazione "approssimato" — da rivalutare dopo primo backtest
3. Durata job "slow" con H2/RSS — provvisoria finché non misurata
4. Calibrazione placeholder (slippage, mappatura confidenza, soglie liquidità) — **blocco esplicito: niente paper trading finché non validati walk-forward**
5. Spazio Supabase con storico esteso — verificare prima di caricare
6. Interazione Modulo G / invalidazione trade come stop-loss bracket — da chiarire prima di STEP 7

---

## Prossima azione consigliata (ordine) — aggiornato 16/09

1. **Continuare a monitorare H1/H2** con mercato aperto: nessuna promozione a `screening_candidates` è ancora avvenuta in condizioni reali (confermato non essere un bug, vedi sezione 0ter) — non richiede intervento, solo tempo/osservazione
2. **Caricare la nuova dashboard v2 su Aruba** (file già committati in `dashboard/` nel repo, sezione 9) — sostituire l'intera cartella `sapta/` esistente, cancellare a mano `test_esecuzione.php` se ancora presente
3. **Testare Sezione 15/16 con un segnale reale** appena Modulo B produce un BUY/SELL vero (fermo dall'11/09) — verificare che `sector_concentration_count`, `portfolio_exposure_pct` e `final_rank_score` si popolino come atteso
4. Decidere il capitale operativo per l'avvio del paper trading (oggi placeholder €1.000 in `capital_state`)
5. Calibrare i pesi placeholder (`context_weights`, `ranking_weights`, soglie liquidità) col backtest walk-forward — già disponibile (sezione 8), ma finora testato solo sul canale rule-based: da ripetere includendo il nuovo ranking (punto 7) una volta che ci sono segnali reali da valutare
6. Stress test dedicati su marzo 2020 / bear 2022 (dati disponibili dal 13/09, backtest specifico ancora da lanciare)
7. Avviare in parallelo la pratica di apertura conto IBKR (paper trading) — non blocca i punti sopra, ma la verifica identità richiede tempo (vedi `chatgpt_implementazione.md`)
