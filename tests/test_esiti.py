import pandas as pd
import pytest

from sdd_insoluti.esiti import FileEsitiNonValido, leggi_esiti, prepara_esiti


def file_banca(righe):
    return pd.DataFrame(righe, columns=["Identificativo ordine", "Causale"])


def test_divide_la_causale_sul_primo_trattino():
    esiti = prepara_esiti(file_banca([["001", "AM04 - Fondi insufficienti"]]))
    assert esiti.loc[0, "codice_causale"] == "AM04"
    assert esiti.loc[0, "causale"] == "Fondi insufficienti"


def test_un_trattino_nella_descrizione_non_la_spezza():
    esiti = prepara_esiti(file_banca([["001", "MD01 - Mandato assente - non valido"]]))
    assert esiti.loc[0, "causale"] == "Mandato assente - non valido"


def test_causale_senza_descrizione():
    esiti = prepara_esiti(file_banca([["001", "am04"]]))
    assert esiti.loc[0, "codice_causale"] == "AM04"
    assert pd.isna(esiti.loc[0, "causale"])


def test_addebito_ripetuto_tiene_ultimo_esito():
    esiti = prepara_esiti(file_banca([
        ["001", "AM04 - Fondi insufficienti"],
        ["002", "AC04 - Conto chiuso"],
        ["001", "AC04 - Conto chiuso"],
    ]))
    assert len(esiti) == 2
    assert esiti.set_index("identificativo_ordine").loc["001", "codice_causale"] == "AC04"


def test_scarta_le_righe_senza_identificativo():
    esiti = prepara_esiti(file_banca([[None, "AM04 - x"], ["  ", "AM04 - x"], [" 003 ", "AM04 - x"]]))
    assert esiti["identificativo_ordine"].tolist() == ["003"]


def test_colonna_obbligatoria_mancante():
    with pytest.raises(FileEsitiNonValido, match="Causale"):
        prepara_esiti(pd.DataFrame({"Identificativo ordine": ["001"]}))


def test_lettura_da_excel_conserva_gli_zeri_iniziali(tmp_path):
    percorso = tmp_path / "esiti.xlsx"
    file_banca([["000000000001", "AM04 - Fondi insufficienti"]]).to_excel(percorso, index=False)
    assert leggi_esiti(percorso).loc[0, "identificativo_ordine"] == "000000000001"
