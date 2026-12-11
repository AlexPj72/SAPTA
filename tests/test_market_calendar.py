"""Calendario di seduta: 2026 corretto (niente chiusura anticipata il 2/7) e 2027 verificato su NYSE e Borsa Italiana."""
from datetime import date, datetime, time, timezone

import pytest

import market_calendar as MC


def close_utc(market, d):
    b = MC.session_bounds(market, d)
    return None if b is None else b[1]


def test_2_luglio_2026_non_e_chiusura_anticipata_usa():
    assert date(2026, 7, 2) not in MC.EARLY_CLOSE['USA']
    assert close_utc('USA', date(2026, 7, 2)) == datetime(2026, 7, 2, 20, 0, tzinfo=timezone.utc)      # 16:00 EDT
    assert MC.session_bounds('USA', date(2026, 7, 3)) is None                                           # Independence Day osservato


def test_chiusure_anticipate_usa_2026_2027():
    assert MC.EARLY_CLOSE['USA'] == {date(2026, 11, 27): time(13, 0), date(2026, 12, 24): time(13, 0),
                                      date(2027, 11, 26): time(13, 0)}
    assert close_utc('USA', date(2027, 11, 26)) == datetime(2027, 11, 26, 18, 0, tzinfo=timezone.utc)   # 13:00 EST
    assert date(2027, 12, 24) in MC.HOLIDAYS['USA'] and date(2027, 12, 24) not in MC.EARLY_CLOSE['USA']   # Natale osservato: chiusura piena (oltre il verificato EU: non interrogabile via session_bounds)


@pytest.mark.parametrize('d', [date(2027, 1, 1), date(2027, 1, 18), date(2027, 2, 15), date(2027, 3, 26), date(2027, 5, 31),
                               date(2027, 6, 18), date(2027, 7, 5), date(2027, 9, 6), date(2027, 11, 25)])
def test_festivi_usa_2027(d):
    assert not MC.is_session_day('USA', d)


@pytest.mark.parametrize('d', [date(2027, 1, 1), date(2027, 3, 26), date(2027, 3, 29)])
def test_festivi_eu_2027(d):
    assert not MC.is_session_day('EU', d)


def test_mercati_diversi_in_giorni_diversi():
    assert MC.is_session_day('USA', date(2027, 3, 29)) and not MC.is_session_day('EU', date(2027, 3, 29))   # Lunedi' dell'Angelo
    assert MC.is_session_day('EU', date(2027, 7, 5)) and not MC.is_session_day('USA', date(2027, 7, 5))
    assert MC.is_session_day('EU', date(2027, 11, 25)) and not MC.is_session_day('USA', date(2027, 11, 25))
    assert MC.is_session_day('EU', date(2027, 5, 31)) and not MC.is_session_day('USA', date(2027, 5, 31))


def test_prima_seduta_2027_e_ora_legale():
    assert MC.is_session_day('USA', date(2027, 1, 4)) and MC.is_session_day('EU', date(2027, 1, 4))
    assert close_utc('USA', date(2027, 1, 4)) == datetime(2027, 1, 4, 21, 0, tzinfo=timezone.utc)       # EST
    assert close_utc('USA', date(2027, 6, 15)) == datetime(2027, 6, 15, 20, 0, tzinfo=timezone.utc)     # EDT
    assert close_utc('EU', date(2027, 6, 15)) == datetime(2027, 6, 15, 15, 30, tzinfo=timezone.utc)     # CEST


def test_oltre_il_verificato_si_ferma():
    assert MC.CALENDAR_VERIFIED_UNTIL == date(2027, 12, 23)
    assert MC.is_session_day('EU', date(2027, 12, 23))
    for d in (date(2027, 12, 24), date(2027, 12, 31), date(2028, 1, 3)):      # 24 e 31/12/2027 EU: mezza giornata con orario non verificato
        with pytest.raises(MC.CalendarNotVerified):
            MC.is_session_day('EU', d)
