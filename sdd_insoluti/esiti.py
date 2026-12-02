"""Lettura del file degli esiti SDD scaricato dalla banca."""
from pathlib import Path

import pandas as pd

COLONNE_OBBLIGATORIE = ("Identificativo ordine", "Causale")
COLONNE_FACOLTATIVE = ("Debitore", "Importo")


class FileEsitiNonValido(ValueError):
    """Il file degli esiti non ha la struttura attesa."""


def leggi_esiti(percorso: Path) -> pd.DataFrame:
    """Legge il file Excel e restituisce una riga per addebito respinto.

    La banca scrive la causale come "AM04 - Fondi insufficienti": viene divisa in codice e
    descrizione sul primo trattino. L'identificativo dell'ordine resta testo, per non perdere
    gli zeri iniziali.
    """
    df = pd.read_excel(percorso, dtype={"Identificativo ordine": str})
    return prepara_esiti(df, nome_file=Path(percorso).name)


def prepara_esiti(df: pd.DataFrame, nome_file: str = "file esiti") -> pd.DataFrame:
    mancanti = [c for c in COLONNE_OBBLIGATORIE if c not in df.columns]
    if mancanti:
        raise FileEsitiNonValido(f"{nome_file}: colonne mancanti {mancanti}")

    esiti = pd.DataFrame({"identificativo_ordine": df["Identificativo ordine"].astype("string").str.strip()})
    parti = df["Causale"].astype("string").str.split("-", n=1, expand=True)
    esiti["codice_causale"] = parti[0].str.strip().str.upper()
    esiti["causale"] = parti[1].str.strip() if 1 in parti.columns else pd.NA
    for colonna in COLONNE_FACOLTATIVE:
        if colonna in df.columns:
            esiti[colonna.lower()] = df[colonna]

    esiti = esiti[esiti["identificativo_ordine"].notna() & (esiti["identificativo_ordine"] != "")]
    # La banca può riportare due volte lo stesso addebito (primo tentativo e ripresentazione):
    # conta l'ultimo esito, quello più in basso nel file.
    return esiti.drop_duplicates("identificativo_ordine", keep="last").reset_index(drop=True)
