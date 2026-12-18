import unittest
from unittest.mock import MagicMock, patch
from database.connection import connection

class MySQLTLSTest(unittest.TestCase):
    def test_tls_verifies_certificate_and_hostname(self):
        environment = {'SALESINTEL_DB_ENGINE': 'mysql', 'SALESINTEL_MYSQL_USER': 'test', 'SALESINTEL_MYSQL_PASSWORD': 'test', 'SALESINTEL_MYSQL_HOST': 'db.example.com', 'SALESINTEL_MYSQL_TLS': 'true', 'SALESINTEL_MYSQL_SSL_CA': 'ca.pem'}
        db = MagicMock()
        with patch.dict('os.environ', environment), patch('mysql.connector.connect', return_value=db) as connect:
            with connection(): pass
        self.assertTrue(connect.call_args.kwargs['ssl_verify_cert'])
        self.assertTrue(connect.call_args.kwargs['ssl_verify_identity'])
        self.assertEqual(connect.call_args.kwargs['ssl_ca'], 'ca.pem')
        db.commit.assert_called_once()

if __name__ == '__main__': unittest.main()
