import re
from datetime import datetime
from decimal import Decimal
from typing import Dict, Optional, Tuple
from email.header import decode_header

class BancolombiaMailAgent:
    # Patrones específicos para correos de Bancolombia
    AMOUNT_PATTERNS = [
        r'\$\s*([\d,\.]+)',  # Formato $1,234.56 o $1.234,56
        r'COP\s*([\d,\.]+)',  # Formato COP 1,234.56
        r'valor de\s*\$?\s*([\d,\.]+)',  # "valor de $1,234.56" o "valor de 1,234.56"
    ]
    
    # Patrones para tipos de transacción
    TRANSACTION_TYPES = {
        'incoming': [
            r'consignación',
            r'transferencia recibida',
            r'depósito',
            r'nómina',
            r'abono',
            r'pago recibido',
        ],
        'outgoing': [
            r'compra',
            r'retiro',
            r'débito',
            r'transferencia realizada',
            r'pago realizado',
            r'cargo',
        ]
    }
    
    # Patrones para comercios/conceptos
    MERCHANT_PATTERNS = [
        r'en\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑa-záéíóúñ\s\&\.\-]+)',  # "en COMERCIO"
        r'a\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑa-záéíóúñ\s\&\.\-]+)',   # "a BENEFICIARIO"
        r'de\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑa-záéíóúñ\s\&\.\-]+)',   # "de PAGADOR"
    ]
    
    # Patrones para fechas
    DATE_PATTERNS = [
        r'(\d{1,2}/\d{1,2}/\d{4})',  # dd/mm/yyyy
        r'(\d{1,2}\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+\d{4})',  # dd mes yyyy
    ]

    @staticmethod
    def normalize_amount(amount_str: str) -> Decimal:
        """
        Normaliza el formato de cantidad a Decimal
        Maneja tanto formato colombiano (1.234,56) como internacional (1,234.56)
        """
        # Eliminar símbolos de moneda y espacios
        clean_amount = amount_str.replace('$', '').replace('COP', '').strip()
        
        # Detectar formato
        if ',' in clean_amount and '.' in clean_amount:
            if clean_amount.find(',') > clean_amount.find('.'):
                # Formato internacional (1,234.56)
                clean_amount = clean_amount.replace(',', '')
            else:
                # Formato colombiano (1.234,56)
                clean_amount = clean_amount.replace('.', '').replace(',', '.')
        elif ',' in clean_amount:
            clean_amount = clean_amount.replace(',', '.')
            
        return Decimal(clean_amount)

    @staticmethod
    def normalize_date(date_str: str) -> datetime:
        """Convierte diferentes formatos de fecha a datetime"""
        # Mapeo de meses en español
        MONTHS = {
            'enero': '01', 'febrero': '02', 'marzo': '03', 'abril': '04',
            'mayo': '05', 'junio': '06', 'julio': '07', 'agosto': '08',
            'septiembre': '09', 'octubre': '10', 'noviembre': '11', 'diciembre': '12'
        }
        
        # Si es formato dd/mm/yyyy
        if '/' in date_str:
            return datetime.strptime(date_str, '%d/%m/%Y')
        
        # Si es formato "dd mes yyyy"
        for month_name, month_num in MONTHS.items():
            if month_name in date_str.lower():
                date_str = date_str.lower().replace(month_name, month_num)
                day, month, year = re.findall(r'(\d+)\s+(\d+)\s+(\d+)', date_str)[0]
                return datetime.strptime(f'{day}/{month}/{year}', '%d/%m/%Y')
        
        raise ValueError(f'Formato de fecha no reconocido: {date_str}')

    def extract_transaction_info(self, email_body: str) -> Dict:
        """
        Extrae información de transacción del cuerpo del correo
        Retorna un diccionario con la información extraída
        """
        # Inicializar resultado
        result = {
            'amount': None,
            'type': None,
            'merchant': None,
            'date': None,
            'description': email_body[:200]  # Primeros 200 caracteres como descripción
        }
        
        # Extraer monto
        for pattern in self.AMOUNT_PATTERNS:
            match = re.search(pattern, email_body, re.IGNORECASE)
            if match:
                try:
                    result['amount'] = self.normalize_amount(match.group(1))
                    break
                except:
                    continue
        
        # Determinar tipo de transacción
        email_body_lower = email_body.lower()
        for trans_type, patterns in self.TRANSACTION_TYPES.items():
            if any(re.search(pattern, email_body_lower) for pattern in patterns):
                result['type'] = trans_type
                break
        
        # Extraer comercio/concepto
        for pattern in self.MERCHANT_PATTERNS:
            match = re.search(pattern, email_body)
            if match:
                result['merchant'] = match.group(1).strip()
                break
        
        # Extraer fecha
        for pattern in self.DATE_PATTERNS:
            match = re.search(pattern, email_body)
            if match:
                try:
                    result['date'] = self.normalize_date(match.group(1))
                    break
                except:
                    continue
        
        return result

    def categorize_transaction(self, transaction: Dict) -> str:
        """
        Categoriza una transacción basada en el comercio y descripción
        """
        # Categorías comunes y sus palabras clave
        CATEGORIES = {
            'Alimentación': ['restaurante', 'café', 'comida', 'almuerzo', 'cena'],
            'Transporte': ['uber', 'taxi', 'transporte', 'gasolina', 'parqueadero'],
            'Compras': ['centro comercial', 'tienda', 'almacen', 'ropa'],
            'Servicios': ['agua', 'luz', 'gas', 'internet', 'teléfono', 'celular'],
            'Entretenimiento': ['cine', 'teatro', 'concierto', 'spotify', 'netflix'],
            'Salud': ['farmacia', 'medicina', 'hospital', 'clínica', 'médico'],
            'Educación': ['universidad', 'colegio', 'curso', 'libro'],
            'Vivienda': ['arriendo', 'alquiler', 'hipoteca', 'mantenimiento'],
            'Ingresos': ['nómina', 'salario', 'honorarios', 'pago recibido'],
        }
        
        # Texto para buscar
        search_text = f"{transaction.get('merchant', '')} {transaction.get('description', '')}".lower()
        
        # Si es un ingreso, directamente categorizar como tal
        if transaction.get('type') == 'incoming':
            return 'Ingresos'
        
        # Buscar en categorías
        for category, keywords in CATEGORIES.items():
            if any(keyword in search_text for keyword in keywords):
                return category
        
        return 'Otros'

    def process_email(self, subject: str, body: str) -> Optional[Dict]:
        """
        Procesa un correo electrónico y retorna la información de la transacción
        """
        # Verificar si es un correo de Bancolombia
        if not any(hint in subject.lower() for hint in ['bancolombia', 'alerta', 'notificación', 'transacción']):
            return None
            
        # Extraer información
        transaction = self.extract_transaction_info(body)
        
        # Si no se pudo extraer monto o tipo, no es una transacción válida
        if not transaction['amount'] or not transaction['type']:
            return None
            
        # Agregar categoría
        transaction['category'] = self.categorize_transaction(transaction)
        
        return transaction
