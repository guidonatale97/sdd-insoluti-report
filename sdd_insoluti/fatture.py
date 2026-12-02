"""Lettura dal database delle fatture collegate agli addebiti respinti."""
import pandas as pd
from sqlalchemy import bindparam, text
from sqlalchemy.engine import Engine

BLOCCO = 500   # identificativi per query: resta sotto il limite di parametri di ogni database

QUERY = text("""
    SELECT
        f.identificativo_ordine,
        f.numero_fattura,
        f.codice_cliente,
        c.ragione_sociale,
        c.email,
        c.cellulare,
        f.importo_totale,
        f.importo_pagato
    FROM fatture f
    JOIN clienti c ON c.codice_cliente = f.codice_cliente
    WHERE f.identificativo_ordine IN :identificativi
""").bindparams(bindparam("identificativi", expanding=True))


def cerca_fatture(engine: Engine, identificativi: list[str]) -> pd.DataFrame:
    """Restituisce le fatture con quegli identificativi, interrogando il database a blocchi."""
    blocchi = []
    with engine.connect() as conn:
        for i in range(0, len(identificativi), BLOCCO):
            parametri = {"identificativi": identificativi[i:i + BLOCCO]}
            blocchi.append(pd.read_sql(QUERY, conn, params=parametri))
    if not blocchi:
        return pd.DataFrame(columns=["identificativo_ordine", "numero_fattura", "codice_cliente", "ragione_sociale",
                                     "email", "cellulare", "importo_totale", "importo_pagato"])
    fatture = pd.concat(blocchi, ignore_index=True)
    fatture["identificativo_ordine"] = fatture["identificativo_ordine"].astype("string")
    return fatture
