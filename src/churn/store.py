"""SQLite persistence with transactional batches, parameterized SQL and safe backups."""
import json
import sqlite3
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from .config import DB
from .data import FEATURES

class Store:
    def __init__(self, path=DB):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as con:
            con.execute('PRAGMA journal_mode=WAL')
            con.executescript('''
            CREATE TABLE IF NOT EXISTS predictions (
              id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, customer_id TEXT NOT NULL,
              probability REAL NOT NULL CHECK(probability BETWEEN 0 AND 1), risk TEXT NOT NULL,
              predicted_churn INTEGER NOT NULL, model_version TEXT NOT NULL,
              source TEXT NOT NULL, features_json TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_customer ON predictions(customer_id);
            CREATE INDEX IF NOT EXISTS idx_created ON predictions(created_at);
            CREATE TABLE IF NOT EXISTS quality_events (
              id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, rows_count INTEGER NOT NULL,
              missing_total_charges INTEGER NOT NULL, rejected INTEGER NOT NULL);
            PRAGMA user_version=1;
            ''')

    @contextmanager
    def connect(self):
        con = sqlite3.connect(self.path, timeout=20)
        try:
            with con:
                yield con
        finally:
            con.close()

    def save(self, result, source='individual'):
        now = datetime.now(timezone.utc).isoformat()
        records = []
        for _, row in result.iterrows():
            features = json.loads(row[FEATURES].to_json())  # NaN => JSON null
            records.append((now, str(row.customerID), float(row.churn_probability), row.risk,
                int(row.predicted_churn), row.model_version, source, json.dumps(features, allow_nan=False)))
        with self.connect() as con:
            con.executemany('INSERT INTO predictions (created_at,customer_id,probability,risk,predicted_churn,model_version,source,features_json) VALUES (?,?,?,?,?,?,?,?)', records)
        return len(records)

    def history(self, customer='', risk='All', limit=10000):
        query = 'SELECT * FROM predictions WHERE instr(lower(customer_id), lower(?)) > 0'
        params = [customer]
        if risk != 'All':
            query += ' AND risk=?'
            params.append(risk)
        query += ' ORDER BY id DESC LIMIT ?'
        params.append(min(max(int(limit), 1), 10000))
        with self.connect() as con:
            return pd.read_sql_query(query, con, params=params)

    def delete(self, ids):
        ids = list({int(i) for i in ids})
        with self.connect() as con:
            con.executemany('DELETE FROM predictions WHERE id=?', [(i,) for i in ids])

    def quality_event(self, quality=None, rejected=False):
        quality = quality or {}
        with self.connect() as con:
            con.execute('INSERT INTO quality_events (created_at,rows_count,missing_total_charges,rejected) VALUES (?,?,?,?)',
                (datetime.now(timezone.utc).isoformat(), quality.get('rows', 0), quality.get('missing_values', {}).get('TotalCharges', 0), int(rejected)))

    def summary(self):
        with self.connect() as con:
            count = con.execute('SELECT count(*) FROM predictions').fetchone()[0]
            daily = pd.read_sql_query('SELECT substr(created_at,1,10) AS day,count(*) AS predictions FROM predictions GROUP BY day', con)
            risk = pd.read_sql_query('SELECT risk,count(*) AS predictions FROM predictions GROUP BY risk', con)
            quality = pd.read_sql_query('SELECT coalesce(sum(rows_count),0) AS rows_count,coalesce(sum(missing_total_charges),0) AS missing_total_charges,coalesce(sum(rejected),0) AS rejected_batches FROM quality_events', con)
        return count, daily, risk, quality

    def backup_bytes(self):
        # SQLite backup API includes committed WAL records in a consistent snapshot.
        with tempfile.TemporaryDirectory() as td:
            target = Path(td) / 'backup.sqlite3'
            with self.connect() as source:
                dest = sqlite3.connect(target)
                try:
                    source.backup(dest)
                finally:
                    dest.close()
            return target.read_bytes()
