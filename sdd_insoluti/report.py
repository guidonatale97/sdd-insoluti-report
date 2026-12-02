"""Scrittura dei file Excel per il reparto crediti."""
from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .riconciliazione import Risultato

INTESTAZIONI = {
    "numero_fattura": "Numero fattura",
    "identificativo_ordine": "Identificativo ordine",
    "codice_cliente": "Codice cliente",
    "ragione_sociale": "Ragione sociale",
    "email": "Email",
    "cellulare": "Cellulare",
    "importo_insoluto": "Importo insoluto",
    "importo_totale": "Importo fattura",
    "importo_pagato": "Importo pagato",
    "codice_causale": "Codice causale",
    "causale": "Causale",
    "tipo_insoluto": "Tipo insoluto",
    "debitore": "Debitore",
    "importo": "Importo addebito",
}
COLONNE_IMPORTO = {"Importo insoluto", "Importo fattura", "Importo pagato", "Importo addebito"}


def scrivi_excel(df: pd.DataFrame, percorso: Path, foglio: str = "Insoluti") -> None:
    df = df.rename(columns=INTESTAZIONI)
    with pd.ExcelWriter(percorso, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=foglio)
        ws = writer.sheets[foglio]
        for cella in ws[1]:
            cella.font = Font(bold=True, color="FFFFFF")
            cella.fill = PatternFill("solid", fgColor="1F3864")
        for indice, colonna in enumerate(df.columns, start=1):
            piu_lungo = df[colonna].astype(str).str.len().max() if len(df) else 0
            ws.column_dimensions[get_column_letter(indice)].width = min(max(len(colonna), piu_lungo) + 2, 50)
            if colonna in COLONNE_IMPORTO:
                for riga in range(2, len(df) + 2):
                    ws.cell(row=riga, column=indice).number_format = "#,##0.00"
        ws.freeze_panes = "A2"


def scrivi_report(risultato: Risultato, cartella: Path, periodo: str) -> list[Path]:
    """Scrive un file per tipo di insoluto, più i file di controllo se non sono vuoti."""
    cartella.mkdir(parents=True, exist_ok=True)
    creati = []
    for tipo, df in risultato.per_tipo.items():
        percorso = cartella / f"{tipo} {periodo}.xlsx"
        scrivi_excel(df, percorso)
        creati.append(percorso)
    controlli = {
        "Identificativi non associati": risultato.non_associati,
        "Fatture già pagate": risultato.gia_pagati,
    }
    for nome, df in controlli.items():
        if len(df):
            percorso = cartella / f"{nome} {periodo}.xlsx"
            scrivi_excel(df, percorso, foglio="Controllo")
            creati.append(percorso)
    return creati
