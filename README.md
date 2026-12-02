# sdd-insoluti-report

Riconciliazione degli **addebiti SDD respinti**: parte dal file degli esiti scaricato dalla banca, recupera dal database fatture e clienti, classifica ogni insoluto in base alla causale SEPA e prepara un file Excel per ogni tipo, pronto per il reparto crediti.

> Tutti i dati sono inventati e generati da `generate_data.py` con seed fisso.

## Il problema

Ogni mese la banca restituisce l'elenco degli addebiti diretti non andati a buon fine. Il file contiene solo l'identificativo dell'ordine e la causale: per sapere quale fattura è rimasta scoperta, di quale cliente e per quale importo bisogna incrociarlo con il gestionale. Fatto a mano con un `CERCA.VERT` è lento e lascia due domande senza risposta:

- **il motivo del respinto**: un conto senza fondi si sollecita, un IBAN errato si corregge, una contestazione va al servizio clienti. Sono tre lavorazioni diverse;
- **le righe che non tornano**: identificativi che il gestionale non conosce, fatture pagate nel frattempo con un bonifico, causali nuove che nessuno ha ancora classificato.

Lo script fa l'incrocio e non lascia cadere nessuna riga: ogni esito del file finisce in un file di lavoro o in un file di controllo.

## Cosa produce

| File | Contenuto |
|---|---|
| `Mancanza di fondi MM_AAAA.xlsx` | Insoluti con causale AM04, da sollecitare |
| `Insoluto tecnico MM_AAAA.xlsx` | IBAN errato, conto chiuso o bloccato, mandato non valido |
| `Contestazione MM_AAAA.xlsx` | Addebiti rifiutati o stornati dal debitore |
| `Da classificare MM_AAAA.xlsx` | Insoluti con una causale assente da `causali.csv` |
| `Identificativi non associati MM_AAAA.xlsx` | Esiti senza fattura nel database |
| `Fatture già pagate MM_AAAA.xlsx` | Esiti su fatture che risultano saldate |

I tipi di insoluto non sono scritti nel codice: vengono da `causali.csv`, che associa ogni codice SEPA a un tipo. Aggiungere un tipo significa aggiungere una riga.

## Architettura

```
 data/esiti_sdd.xlsx        database (DATABASE_URL)       causali.csv
         │                          │                          │
    leggi_esiti()             cerca_fatture()            leggi_causali()
  codice e descrizione      query a blocchi di 500             │
  zeri iniziali intatti     con parametri                      │
         └───────────────┬──────────┘                          │
                         ▼                                     │
                    riconcilia() ◄─────────────────────────────┘
                         │
          ┌──────────────┼────────────────┐
          ▼              ▼                ▼
      per tipo     non associati     già pagati
          └──────────────┼────────────────┘
                         ▼
                  scrivi_report()        un file Excel per gruppo
```

| File | Ruolo |
|---|---|
| `sdd_insoluti/esiti.py` | Lettura e pulizia del file della banca |
| `sdd_insoluti/fatture.py` | Ricerca delle fatture nel database con SQLAlchemy |
| `sdd_insoluti/riconciliazione.py` | Incrocio, calcolo dell'importo insoluto, classificazione |
| `sdd_insoluti/report.py` | File Excel formattati |
| `sdd_insoluti/main.py` | Punto di ingresso da riga di comando |
| `causali.csv` | Codice SEPA, descrizione, tipo di insoluto |
| `generate_data.py` | Crea 1.500 fatture finte e un file di esiti con 125 righe |
| `tests/` | Test con pytest su SQLite in memoria |

## Come eseguirlo

Con Python 3.11:

```bash
pip install -r requirements.txt
python generate_data.py
python -m sdd_insoluti.main data/esiti_sdd.xlsx --periodo 06_2026
```

I file vengono salvati in `output/`. I test si lanciano con `pytest`.

Per leggere le fatture da PostgreSQL copia `.env.example` in `.env` e imposta `DATABASE_URL` (serve anche `pip install psycopg2-binary`).

## Scelte tecniche

- **Nessuna riga persa**: un test verifica che la somma di insoluti classificati, non associati e già pagati sia uguale alle righe del file della banca. È il controllo che a mano si salta.
- **Identificativi come testo**: nei flussi bancari iniziano con degli zeri, e letti come numeri non troverebbero più la fattura.
- **Query con parametri e a blocchi**: gli identificativi non vengono mai concatenati nell'SQL, e 500 per volta restano sotto il limite di parametri di qualunque database.
- **Importo insoluto ricalcolato**: è il totale della fattura meno il pagato registrato nel gestionale, quindi un bonifico arrivato dopo il respinto riduce o azzera il sollecito.
- **Causali sconosciute in evidenza**: una causale assente dalla tabella non blocca il lavoro e non sparisce. Finisce in un file a parte e il codice viene stampato a fine esecuzione.
- **Ultimo esito per addebito**: se la banca riporta due volte lo stesso ordine (primo tentativo e ripresentazione) conta la riga più recente.

## Possibili miglioramenti

- Lettura diretta dei flussi bancari in formato `pain.002` o `camt.054`, senza passare da Excel.
- Storico degli insoluti per cliente, per riconoscere chi è al terzo respinto.
- Invio automatico dei file al reparto crediti.
- Importi in `Decimal` invece di `float`.
