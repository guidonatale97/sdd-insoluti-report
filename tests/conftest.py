import sys
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine

# Permette ai test di importare il pacchetto "sdd_insoluti" dalla radice del progetto
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture
def causali():
    return pd.DataFrame({
        "codice": ["AM04", "AC04", "MD06"],
        "descrizione": ["Fondi insufficienti", "Conto chiuso", "Rimborso richiesto dal debitore"],
        "tipo_insoluto": ["Mancanza di fondi", "Insoluto tecnico", "Contestazione"],
    })


@pytest.fixture
def engine():
    """Database SQLite in memoria con quattro fatture."""
    engine = create_engine("sqlite://")
    pd.DataFrame({
        "codice_cliente": ["C1", "C2"],
        "ragione_sociale": ["Rossi Mario", "Bianchi Anna"],
        "email": ["rossi@example.com", "bianchi@example.com"],
        "cellulare": ["+39 000 0000001", "+39 000 0000002"],
    }).to_sql("clienti", engine, index=False)
    pd.DataFrame({
        "numero_fattura": ["F1", "F2", "F3", "F4"],
        "identificativo_ordine": ["000000000001", "000000000002", "000000000003", "000000000004"],
        "codice_cliente": ["C1", "C1", "C2", "C2"],
        "importo_totale": [100.0, 80.0, 60.0, 40.0],
        "importo_pagato": [0.0, 30.0, 60.0, 0.0],
    }).to_sql("fatture", engine, index=False)
    return engine
