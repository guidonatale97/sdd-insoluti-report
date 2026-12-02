"""Crea i dati finti del progetto: database delle fatture e file degli esiti SDD della banca.

Il seed è fisso, quindi i dati sono sempre gli stessi. Nel file degli esiti ci sono apposta
alcuni casi da gestire: identificativi senza fattura, una causale non in tabella, fatture
pagate nel frattempo e un addebito riportato due volte.
"""
import os
import random
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

RADICE = Path(__file__).resolve().parent
SEED = 42
N_CLIENTI = 400
N_FATTURE = 1500
N_ESITI = 120

COGNOMI = ["Rossi", "Russo", "Ferrari", "Esposito", "Bianchi", "Romano", "Colombo", "Ricci", "Marino", "Greco"]
NOMI = ["Maria", "Giuseppe", "Anna", "Antonio", "Giulia", "Luca", "Sara", "Marco", "Elena", "Paolo"]


def main() -> None:
    rnd = random.Random(SEED)
    (RADICE / "data").mkdir(exist_ok=True)
    load_dotenv(RADICE / ".env")
    engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///data/fatture.db"))

    clienti = pd.DataFrame([{
        "codice_cliente": f"C{n:05d}",
        "ragione_sociale": f"{rnd.choice(COGNOMI)} {rnd.choice(NOMI)}",
        "email": f"cliente{n}@example.com",
        "cellulare": f"+39 000 {n:07d}",          # numeri volutamente inesistenti
    } for n in range(1, N_CLIENTI + 1)])

    fatture = pd.DataFrame([{
        "numero_fattura": f"2026/{n:06d}",
        "identificativo_ordine": f"{n:012d}",     # con zeri iniziali, come nei flussi bancari
        "codice_cliente": f"C{rnd.randint(1, N_CLIENTI):05d}",
        "importo_totale": round(rnd.uniform(30, 250), 2),
        "importo_pagato": 0.0,
    } for n in range(1, N_FATTURE + 1)])

    causali = pd.read_csv(RADICE / "causali.csv")
    pesi = [55 if c == "AM04" else 5 for c in causali["codice"]]
    respinte = fatture.sample(N_ESITI, random_state=SEED)

    esiti = []
    for _, fattura in respinte.iterrows():
        causale = causali.iloc[rnd.choices(range(len(causali)), weights=pesi)[0]]
        esiti.append({
            "Identificativo ordine": fattura["identificativo_ordine"],
            "Debitore": clienti.set_index("codice_cliente").loc[fattura["codice_cliente"], "ragione_sociale"],
            "Importo": fattura["importo_totale"],
            "Causale": f"{causale['codice']} - {causale['descrizione']}",
        })
    esiti[3]["Causale"] = "ZZ99 - Causale non codificata"                      # codice non in tabella
    esiti.append(dict(esiti[10]))                                               # addebito riportato due volte
    for n in range(1, 5):                                                       # addebiti di un altro flusso
        esiti.append({"Identificativo ordine": f"9{n:011d}", "Debitore": "Sconosciuto", "Importo": 50.0,
                      "Causale": "AM04 - Fondi insufficienti"})

    # Tre clienti hanno pagato con bonifico dopo il respinto, due solo in parte.
    for posizione, quota in zip([20, 21, 22, 23, 24], [1, 1, 1, 0.5, 0.4]):
        ordine = esiti[posizione]["Identificativo ordine"]
        riga = fatture["identificativo_ordine"] == ordine
        fatture.loc[riga, "importo_pagato"] = (fatture.loc[riga, "importo_totale"] * quota).round(2)

    clienti.to_sql("clienti", engine, if_exists="replace", index=False)
    fatture.to_sql("fatture", engine, if_exists="replace", index=False)
    pd.DataFrame(esiti).to_excel(RADICE / "data" / "esiti_sdd.xlsx", index=False)
    print(f"clienti: {len(clienti)}, fatture: {len(fatture)}, esiti nel file della banca: {len(esiti)}")


if __name__ == "__main__":
    main()
