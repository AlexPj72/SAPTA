<?php
// Uso: php tests/php/test_price_status.php [dump]   (estrae il blocco pf_market da dashboard/portafoglio.php, senza eseguire la pagina)
$src = file_get_contents(__DIR__ . '/../../dashboard/portafoglio.php');
if (!preg_match('/\/\/ BEGIN pf_market.*?\n(.*?)\/\/ END pf_market/s', $src, $m)) { fwrite(STDERR, "blocco pf_market non trovato\n"); exit(2); }
eval($m[1]);
if (($argv[1] ?? '') === 'dump') { echo json_encode(['USA' => pf_cal('USA'), 'EU' => pf_cal('EU'), 'verified' => PF_CAL_VERIFIED_UNTIL]); exit(0); }

$fail = 0;
function t($name, $market, $price, $now, $needle, $absent = null) {
    global $fail;
    $out = pf_price_status($market, $price, new DateTime($now, new DateTimeZone('UTC')));
    $ok = strpos($out, $needle) !== false && ($absent === null || strpos($out, $absent) === false);
    if (!$ok) { $fail++; }
    printf("%s  %-52s -> %s\n", $ok ? 'OK  ' : 'FAIL', $name, $out);
}
t('USA aperto, prezzo di 20 min',                    'USA', '2026-12-09 16:30:00', '2026-12-09 16:50:00', '✅', 'NON AGG');
t('USA aperto, prezzo di 65 min = in ritardo',       'USA', '2026-12-09 15:45:00', '2026-12-09 16:50:00', 'NON AGGIORNATO');
t('USA notte = chiuso',                              'USA', '2026-12-09 20:45:00', '2026-12-09 23:00:00', 'borsa chiusa', 'NON AGG');
t('USA sabato = chiuso',                             'USA', '2026-12-11 20:45:00', '2026-12-12 16:00:00', 'borsa chiusa', 'NON AGG');
t('USA 25/12 (festivo) = festivo, non in ritardo',   'USA', '2026-12-24 17:45:00', '2026-12-25 16:00:00', 'giornata festiva', 'NON AGG');
t('USA 24/12 dopo chiusura anticipata 13:00 ET',     'USA', '2026-12-24 17:45:00', '2026-12-24 18:30:00', 'borsa chiusa', 'NON AGG');
t('USA 24/12 prima delle 13:00 ET = aperto',         'USA', '2026-12-24 17:15:00', '2026-12-24 17:30:00', '✅');
t('USA apertura 9:40 ET, prezzo di ieri = grazia',   'USA', '2026-12-09 20:45:00', '2026-12-10 14:40:00', 'apertura in corso', 'NON AGG');
t('USA 9:54 ET (24 min), prezzo di ieri = grazia',   'USA', '2026-12-09 20:45:00', '2026-12-10 14:54:00', 'apertura in corso');
t('USA 10:05 ET, prezzo di ieri = in ritardo',       'USA', '2026-12-09 20:45:00', '2026-12-10 15:05:00', 'NON AGGIORNATO');
t('USA 2/7/2026 (EDT) NON e\' chiusura anticipata: 13:30 EDT aperto', 'USA', '2026-07-02 17:00:00', '2026-07-02 17:30:00', '✅', 'borsa chiusa');
t('USA 2/7/2026 15:30 EDT ancora aperto',            'USA', '2026-07-02 19:00:00', '2026-07-02 19:30:00', '✅', 'borsa chiusa');
t('USA 2/7/2026 dopo le 16:00 EDT = chiuso',         'USA', '2026-07-02 19:45:00', '2026-07-02 20:30:00', 'borsa chiusa');
t('USA 3/7/2026 (Independence Day osservato)',       'USA', '2026-07-02 19:45:00', '2026-07-03 16:00:00', 'giornata festiva', 'NON AGG');
t('USA 27/11/2026 chiusura anticipata 13:00 ET',     'USA', '2026-11-27 17:45:00', '2026-11-27 18:30:00', 'borsa chiusa');
t('EU aperto, prezzo di 47 min = ok (ritardo .MI)',  'EU',  '2026-12-10 09:13:00', '2026-12-10 10:00:00', '✅', 'NON AGG');
t('EU aperto, prezzo di 61 min = in ritardo',        'EU',  '2026-12-10 08:59:00', '2026-12-10 10:00:00', 'NON AGGIORNATO');
t('EU 24/12 (festivo)',                              'EU',  '2026-12-23 16:15:00', '2026-12-24 10:00:00', 'giornata festiva', 'NON AGG');
t('EU apertura 9:40 Roma, prezzo di ieri = grazia',  'EU',  '2026-12-09 16:15:00', '2026-12-10 08:40:00', 'apertura in corso');
t('EU dopo 17:30 Roma = chiuso',                     'EU',  '2026-12-10 15:45:00', '2026-12-10 17:00:00', 'borsa chiusa', 'NON AGG');
t('oltre calendario verificato: solo feriale',       'USA', '2028-01-04 15:00:00', '2028-01-04 16:00:00', 'NON AGGIORNATO');
t('USA 1/1/2027 festivo',                            'USA', '2026-12-31 20:45:00', '2027-01-01 16:00:00', 'giornata festiva', 'NON AGG');
t('EU 1/1/2027 festivo',                             'EU',  '2026-12-30 16:15:00', '2027-01-01 10:00:00', 'giornata festiva', 'NON AGG');
t('EU 29/3/2027 Lunedi dell\'Angelo = festivo',      'EU',  '2027-03-26 16:15:00', '2027-03-29 10:00:00', 'giornata festiva', 'NON AGG');
t('USA 29/3/2027 (stesso giorno) = aperto',          'USA', '2027-03-29 14:00:00', '2027-03-29 14:30:00', '✅');
t('USA 26/3/2027 Good Friday festivo',               'USA', '2027-03-25 20:45:00', '2027-03-26 15:00:00', 'giornata festiva', 'NON AGG');
t('EU 26/3/2027 Venerdi Santo festivo',              'EU',  '2027-03-25 16:15:00', '2027-03-26 10:00:00', 'giornata festiva', 'NON AGG');
t('USA 5/7/2027 Independence Day osservato',         'USA', '2027-07-02 19:45:00', '2027-07-05 16:00:00', 'giornata festiva', 'NON AGG');
t('USA 25/11/2027 Thanksgiving festivo',             'USA', '2027-11-24 20:45:00', '2027-11-25 16:00:00', 'giornata festiva', 'NON AGG');
t('USA 26/11/2027 prima delle 13:00 ET = aperto',    'USA', '2027-11-26 17:15:00', '2027-11-26 17:30:00', '✅');
t('USA 26/11/2027 dopo le 13:00 ET = chiuso',        'USA', '2027-11-26 17:45:00', '2027-11-26 18:30:00', 'borsa chiusa', 'NON AGG');
$none = pf_price_status('USA', null);
if ($none !== 'n.d.') { $fail++; echo "FAIL  prezzo nullo -> $none\n"; } else echo "OK    prezzo nullo -> n.d.\n";
echo $fail ? "\n$fail test FALLITI\n" : "\ntutti i test passano\n";
exit($fail ? 1 : 0);
