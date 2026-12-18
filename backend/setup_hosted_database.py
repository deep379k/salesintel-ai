"""Initialize an empty hosted MySQL-compatible database and its first admin.

Run interactively, before deploying. Credentials are requested privately and are
kept only in process memory. Existing accounts and tables are not overwritten.
"""
from getpass import getpass
from pathlib import Path
import secrets
import mysql.connector
import certifi
from authentication.security import password_hash


def main():
    host = input('Database host: ').strip()
    port = int(input('Database port [4000]: ').strip() or '4000')
    database = input('Existing database name [test]: ').strip() or 'test'
    user = input('Database username: ').strip()
    password = getpass('Database password: ')
    if not host or not user or not password:
        raise ValueError('Host, username and password are required.')
    db = mysql.connector.connect(host=host, port=port, database=database, user=user,
                                 password=password, ssl_ca=certifi.where(), ssl_verify_cert=True, ssl_verify_identity=True)
    try:
        with db.cursor() as cursor:
            schema = (Path(__file__).parent / 'database' / 'mysql_schema.sql').read_text(encoding='utf-8')
            for statement in schema.split(';'):
                if statement.strip():
                    cursor.execute(statement)
            db.commit()
            cursor.execute('SELECT COUNT(*) FROM users')
            if cursor.fetchone()[0]:
                print('Tables are ready. Existing accounts were left unchanged.')
                return
            username = input('New application administrator username: ').strip().lower()
            admin_password = getpass('New application administrator password (at least 12 characters): ')
            confirm = getpass('Confirm administrator password: ')
            if not 3 <= len(username) <= 80 or not 12 <= len(admin_password) <= 256 or admin_password != confirm:
                raise ValueError('Invalid username or password, or passwords do not match. No administrator was created.')
            salt = secrets.token_hex(16)
            cursor.execute('INSERT INTO users (username, salt, password_hash, role) VALUES (%s, %s, %s, %s)',
                           (username, salt, password_hash(admin_password, salt), 'admin'))
            db.commit()
            print('Tables and administrator account are ready.')
    finally:
        db.close()

if __name__ == '__main__':
    main()
