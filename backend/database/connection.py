from pathlib import Path
import os
import sqlite3
from contextlib import contextmanager

DB_PATH = Path(os.environ.get('SALESINTEL_DB_PATH', str(Path(__file__).resolve().parent.parent / 'salesintel.db')))

class MySQLRow(dict):
    def __getitem__(self, key):
        return list(self.values())[key] if isinstance(key, int) else super().__getitem__(key)

class MySQLResult:
    def __init__(self, cursor):
        self.cursor = cursor
        self.lastrowid = cursor.lastrowid
        self.rowcount = cursor.rowcount
    def fetchone(self):
        row = self.cursor.fetchone()
        return MySQLRow(row) if row is not None else None
    def fetchall(self):
        return [MySQLRow(row) for row in self.cursor.fetchall()]
    def __iter__(self):
        return iter(self.fetchall())

class MySQLConnection:
    def __init__(self, db):
        self.db = db
    def execute(self, sql, params=()):
        if sql.strip().upper() == 'BEGIN IMMEDIATE':
            # Serialize operations which relied on SQLite's single writer lock.
            cursor = self.db.cursor(dictionary=True, buffered=True)
            cursor.execute('SELECT id FROM automation_settings WHERE id=1 FOR UPDATE')
            return MySQLResult(cursor)
        sql = sql.replace('INSERT OR IGNORE', 'INSERT IGNORE').replace(' COLLATE NOCASE', '').replace('?', '%s')
        cursor = self.db.cursor(dictionary=True, buffered=True)
        cursor.execute(sql, tuple(params))
        return MySQLResult(cursor)

@contextmanager
def connection():
    if os.environ.get('SALESINTEL_DB_ENGINE') == 'mysql':
        import mysql.connector
        mysql_options = dict(host=os.environ.get('SALESINTEL_MYSQL_HOST', '127.0.0.1'), port=int(os.environ.get('SALESINTEL_MYSQL_PORT', '3306')), user=os.environ['SALESINTEL_MYSQL_USER'], password=os.environ['SALESINTEL_MYSQL_PASSWORD'], database=os.environ.get('SALESINTEL_MYSQL_DATABASE', 'salesintel_ai'), client_flags=[mysql.connector.ClientFlag.FOUND_ROWS])
        if os.environ.get('SALESINTEL_MYSQL_TLS', '').lower() == 'true':
            mysql_options.update(ssl_verify_cert=True, ssl_verify_identity=True)
            if os.environ.get('SALESINTEL_MYSQL_SSL_CA'):
                mysql_options['ssl_ca'] = os.environ['SALESINTEL_MYSQL_SSL_CA']
        db = mysql.connector.connect(**mysql_options)
        try:
            yield MySQLConnection(db)
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()
        return
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()

