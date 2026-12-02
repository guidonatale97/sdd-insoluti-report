"""Incrocio tra esiti della banca, fatture e tabella delle causali."""
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

SENZA_TIPO = "Da classificare"


@dataclass
class Risultato:
    """Esito della riconciliazione: ogni riga del file della banca finisce in uno di questi gruppi."""
    per_tipo: dict[str, pd.DataFrame]       # insoluti da lavorare, divisi per tipo
    non_associati: pd.DataFrame             # esiti senza fattura nel database
    gia_pagati: pd.DataFrame                # esiti su fatture che risultano già saldate
    codici_sconosciuti: list[str] = field(default_factory=list)

    @property
    def righe_classificate(self) -> int:
        return sum(len(df) for df in self.per_tipo.values())


def leggi_causali(percorso: Path) -> pd.DataFrame:
    causali = pd.read_csv(percorso, dtype=str)
    causali["codice"] = causali["codice"].str.strip().str.upper()
    return causali.drop_duplicates("codice")


def riconcilia(esiti: pd.DataFrame, fatture: pd.DataFrame, causali: pd.DataFrame) -> Risultato:
    unione = esiti.merge(fatture, on="identificativo_ordine", how="left", indicator=True)

    non_associati = unione.loc[unione["_merge"] == "left_only", esiti.columns].reset_index(drop=True)
    trovati = unione[unione["_merge"] == "both"].drop(columns="_merge").copy()

    trovati["importo_insoluto"] = (trovati["importo_totale"] - trovati["importo_pagato"]).round(2)
    gia_pagati = trovati[trovati["importo_insoluto"] <= 0].reset_index(drop=True)
    insoluti = trovati[trovati["importo_insoluto"] > 0]

    insoluti = insoluti.merge(causali[["codice", "tipo_insoluto"]], left_on="codice_causale", right_on="codice",
                              how="left").drop(columns="codice")
    sconosciuti = sorted(insoluti.loc[insoluti["tipo_insoluto"].isna(), "codice_causale"].dropna().unique())
    insoluti["tipo_insoluto"] = insoluti["tipo_insoluto"].fillna(SENZA_TIPO)

    colonne = ["numero_fattura", "identificativo_ordine", "codice_cliente", "ragione_sociale", "email", "cellulare",
               "importo_insoluto", "codice_causale", "causale", "tipo_insoluto"]
    per_tipo = {
        tipo: gruppo[colonne].sort_values("importo_insoluto", ascending=False).reset_index(drop=True)
        for tipo, gruppo in insoluti.groupby("tipo_insoluto", sort=True)
    }
    return Risultato(per_tipo, non_associati, gia_pagati, sconosciuti)
