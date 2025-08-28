import unittest
from datetime import datetime
from decimal import Decimal
from finance_app.agent.bancolombia_mail_agent import BancolombiaMailAgent

class TestBancolombiaMailAgent(unittest.TestCase):
    def setUp(self):
        self.agent = BancolombiaMailAgent()

    def test_normalize_amount(self):
        # Test diferentes formatos de cantidad
        test_cases = [
            ('1,234.56', Decimal('1234.56')),
            ('1.234,56', Decimal('1234.56')),
            ('1234.56', Decimal('1234.56')),
            ('1234,56', Decimal('1234.56')),
            ('1,234', Decimal('1234.00')),
        ]
        
        for input_str, expected in test_cases:
            with self.subTest(input_str=input_str):
                result = self.agent.normalize_amount(input_str)
                self.assertEqual(result, expected)

    def test_normalize_date(self):
        # Test diferentes formatos de fecha
        test_cases = [
            ('15/12/2023', datetime(2023, 12, 15)),
            ('15 diciembre 2023', datetime(2023, 12, 15)),
            ('1/1/2024', datetime(2024, 1, 1)),
        ]
        
        for input_str, expected in test_cases:
            with self.subTest(input_str=input_str):
                result = self.agent.normalize_date(input_str)
                self.assertEqual(result, expected)

    def test_extract_transaction_info_compra(self):
        email_body = """
        Apreciado cliente,
        Le informamos que se ha realizado una compra por valor de $123.456 
        en ALMACENES EXITO el día 15/12/2023.
        """
        
        result = self.agent.extract_transaction_info(email_body)
        
        self.assertEqual(result['amount'], Decimal('123.456'))
        self.assertEqual(result['type'], 'outgoing')
        self.assertEqual(result['merchant'], 'ALMACENES EXITO')
        self.assertEqual(result['date'].date(), datetime(2023, 12, 15).date())

    def test_extract_transaction_info_transferencia(self):
        email_body = """
        Apreciado cliente,
        Le informamos que ha recibido una transferencia por valor de $500.000 
        de EMPRESA XYZ el día 15 diciembre 2023.
        """
        
        result = self.agent.extract_transaction_info(email_body)
        
        self.assertEqual(result['amount'], Decimal('500.000'))
        self.assertEqual(result['type'], 'incoming')
        self.assertEqual(result['merchant'], 'EMPRESA XYZ')
        self.assertEqual(result['date'].date(), datetime(2023, 12, 15).date())

    def test_categorize_transaction(self):
        # Test diferentes tipos de transacciones
        test_cases = [
            # Compras en restaurantes
            ({
                'merchant': 'RESTAURANTE ABC',
                'description': 'Compra en restaurante',
                'type': 'outgoing'
            }, 'Alimentación'),
            
            # Transporte
            ({
                'merchant': 'UBER',
                'description': 'Servicio de transporte',
                'type': 'outgoing'
            }, 'Transporte'),
            
            # Ingresos
            ({
                'merchant': 'EMPRESA XYZ',
                'description': 'Pago de nómina',
                'type': 'incoming'
            }, 'Ingresos'),
            
            # Categoría por defecto
            ({
                'merchant': 'TIENDA DESCONOCIDA',
                'description': 'Transacción sin categoría específica',
                'type': 'outgoing'
            }, 'Otros')
        ]
        
        for transaction, expected_category in test_cases:
            with self.subTest(transaction=transaction):
                result = self.agent.categorize_transaction(transaction)
                self.assertEqual(result, expected_category)

    def test_process_email(self):
        # Test email válido de Bancolombia
        subject = "Bancolombia - Alerta de Transacción"
        body = """
        Apreciado cliente,
        Le informamos que se ha realizado una compra por valor de $50.000 
        en NETFLIX el día 15/12/2023.
        """
        
        result = self.agent.process_email(subject, body)
        
        self.assertIsNotNone(result)
        self.assertEqual(result['amount'], Decimal('50.000'))
        self.assertEqual(result['type'], 'outgoing')
        self.assertEqual(result['merchant'], 'NETFLIX')
        self.assertEqual(result['category'], 'Entretenimiento')
        
        # Test email no relacionado con Bancolombia
        subject = "Promoción especial"
        body = "Ofertas especiales para ti..."
        
        result = self.agent.process_email(subject, body)
        self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()
