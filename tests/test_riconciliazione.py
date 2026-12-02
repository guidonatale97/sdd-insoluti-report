import pandas as pd
import pytest

from sdd_insoluti.esiti import prepara_esiti
from sdd_insoluti.fatture import cerca_fatture
from sdd_insoluti.main import main
from sdd_insoluti.riconciliazione import SENZA_TIPO, riconcilia


def esiti_da(righe):
    return prepara_esiti(pd.DataFrame(righe, columns=["Identificativo ordine", "Causale"]))


def esegui(engine, causali, righe):
    esiti = esiti_da(righe)
    fatture = cerca_fatture(engine, esiti["identificativo_ordine"].tolist())
    return riconcilia(esiti, fatture, causali)


def test_divide_gli_insoluti_per_tipo(engine, causali):
    risultato = esegui(engine, causali, [
        ["000000000001", "AM04 - Fondi insufficienti"],
        ["000000000004", "AC04 - Conto chiuso"],
    ])
    assert set(risultato.per_tipo) == {"Mancanza di fondi", "Insoluto tecnico"}
    assert risultato.per_tipo["Mancanza di fondi"]["numero_fattura"].tolist() == ["F1"]
    assert risultato.per_tipo["Insoluto tecnico"]["numero_fattura"].tolist() == ["F4"]


def test_importo_insoluto_al_netto_del_pagato(engine, causali):
    risultato = esegui(engine, causali, [["000000000002", "AM04 - Fondi insufficienti"]])
    assert risultato.per_tipo["Mancanza di fondi"].loc[0, "importo_insoluto"] == pytest.approx(50.0)


def test_fattura_gia_pagata_va_nei_controlli(engine, causali):
    risultato = esegui(engine, causali, [["000000000003", "AM04 - Fondi insufficienti"]])
    assert risultato.per_tipo == {}
    assert risultato.gia_pagati["numero_fattura"].tolist() == ["F3"]


def test_identificativo_senza_fattura(engine, causali):
    risultato = esegui(engine, causali, [
        ["000000000001", "AM04 - Fondi insufficienti"],
        ["999999999999", "AM04 - Fondi insufficienti"],
    ])
    assert risultato.non_associati["identificativo_ordine"].tolist() == ["999999999999"]
    assert risultato.righe_classificate == 1


def test_causale_non_in_tabella_viene_segnalata(engine, causali):
    risultato = esegui(engine, causali, [["000000000001", "ZZ99 - Causale nuova"]])
    assert risultato.codici_sconosciuti == ["ZZ99"]
    assert list(risultato.per_tipo) == [SENZA_TIPO]


def test_ogni_riga_del_file_finisce_in_un_solo_gruppo(engine, causali):
    righe = [
        ["000000000001", "AM04 - Fondi insufficienti"],
        ["000000000002", "MD06 - Rimborso richiesto dal debitore"],
        ["000000000003", "AM04 - Fondi insufficienti"],
        ["000000000004", "ZZ99 - Causale nuova"],
        ["999999999999", "AC04 - Conto chiuso"],
    ]
    risultato = esegui(engine, causali, righe)
    totale = risultato.righe_classificate + len(risultato.non_associati) + len(risultato.gia_pagati)
    assert totale == len(righe)


def test_ricerca_a_blocchi(engine, monkeypatch):
    monkeypatch.setattr("sdd_insoluti.fatture.BLOCCO", 2)
    identificativi = ["000000000001", "000000000002", "000000000003", "000000000004"]
    assert len(cerca_fatture(engine, identificativi)) == 4


def test_esecuzione_completa_scrive_i_file(tmp_path, monkeypatch):
    db = tmp_path / "fatture.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db}")
    from sqlalchemy import create_engine
    engine = create_engine(f"sqlite:///{db}")
    pd.DataFrame({"codice_cliente": ["C1"], "ragione_sociale": ["Rossi Mario"], "email": ["r@example.com"],
                  "cellulare": ["+39 000 0000001"]}).to_sql("clienti", engine, index=False)
    pd.DataFrame({"numero_fattura": ["F1"], "identificativo_ordine": ["000000000001"], "codice_cliente": ["C1"],
                  "importo_totale": [100.0], "importo_pagato": [0.0]}).to_sql("fatture", engine, index=False)
    file_esiti = tmp_path / "esiti.xlsx"
    pd.DataFrame({"Identificativo ordine": ["000000000001", "777"],
                  "Causale": ["AM04 - Fondi insufficienti", "AM04 - Fondi insufficienti"]}).to_excel(file_esiti, index=False)

    codice = main([str(file_esiti), "--periodo", "06_2026", "--output", str(tmp_path / "out")])

    assert codice == 0
    creati = sorted(p.name for p in (tmp_path / "out").iterdir())
    assert creati == ["Identificativi non associati 06_2026.xlsx", "Mancanza di fondi 06_2026.xlsx"]
    letto = pd.read_excel(tmp_path / "out" / "Mancanza di fondi 06_2026.xlsx", dtype=str)
    assert letto.loc[0, "Identificativo ordine"] == "000000000001"
