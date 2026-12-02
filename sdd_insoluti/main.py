"""Genera i file degli insoluti SDD del mese a partire dal file degli esiti della banca.

Uso:  python -m sdd_insoluti.main data/esiti_sdd.xlsx [--periodo 06_2026]
"""
import argparse
import os
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine

from .esiti import FileEsitiNonValido, leggi_esiti
from .fatture import cerca_fatture
from .report import scrivi_report
from .riconciliazione import leggi_causali, riconcilia

RADICE = Path(__file__).resolve().parents[1]


def main(argomenti: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file_esiti", type=Path, help="file Excel degli esiti SDD")
    parser.add_argument("--periodo", default=date.today().strftime("%m_%Y"),
                        help="etichetta nei nomi dei file, es. 06_2026 (predefinita: mese corrente)")
    parser.add_argument("--causali", type=Path, default=RADICE / "causali.csv")
    parser.add_argument("--output", type=Path, default=RADICE / "output")
    args = parser.parse_args(argomenti)

    load_dotenv(RADICE / ".env")
    url = os.getenv("DATABASE_URL", "sqlite:///data/fatture.db")

    try:
        esiti = leggi_esiti(args.file_esiti)
    except (FileNotFoundError, FileEsitiNonValido) as errore:
        print(f"ERRORE: {errore}")
        return 1
    if esiti.empty:
        print("ERRORE: nessun identificativo ordine nel file degli esiti")
        return 1
    print(f"{args.file_esiti.name}: {len(esiti)} addebiti respinti")

    fatture = cerca_fatture(create_engine(url), esiti["identificativo_ordine"].tolist())
    risultato = riconcilia(esiti, fatture, leggi_causali(args.causali))

    for tipo, df in risultato.per_tipo.items():
        print(f"  {tipo}: {len(df)} fatture, {df['importo_insoluto'].sum():,.2f} euro")
    if len(risultato.non_associati):
        print(f"  ATTENZIONE: {len(risultato.non_associati)} identificativi senza fattura nel database")
    if len(risultato.gia_pagati):
        print(f"  ATTENZIONE: {len(risultato.gia_pagati)} esiti su fatture che risultano già pagate")
    if risultato.codici_sconosciuti:
        print(f"  ATTENZIONE: causali assenti da {args.causali.name}: {', '.join(risultato.codici_sconosciuti)}")

    for percorso in scrivi_report(risultato, args.output, args.periodo):
        print(f"Creato: {percorso}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
