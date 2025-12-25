"""
Data Parsers for E-Commerce Platforms
Parses transaction files from Razorpay, Flipkart, and Amazon
"""

import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime
from abc import ABC, abstractmethod
import logging
from tally_connector import Transaction

logger = logging.getLogger(__name__)


class BaseParser(ABC):
    """Base class for platform parsers"""

    # Column mappings - to be overridden by subclasses
    COLUMN_MAPPING = {}

    def __init__(self, file_path: str):
        """
        Initialize parser

        Args:
            file_path: Path to transaction file (Excel/CSV)
        """
        self.file_path = file_path
        self.df = None

    def load_file(self) -> pd.DataFrame:
        """Load Excel or CSV file into DataFrame"""
        try:
            if self.file_path.endswith('.csv'):
                self.df = pd.read_csv(self.file_path)
            elif self.file_path.endswith(('.xlsx', '.xls')):
                self.df = pd.read_excel(self.file_path)
            else:
                raise ValueError(f"Unsupported file format: {self.file_path}")

            logger.info(f"Loaded {len(self.df)} rows from {self.file_path}")
            return self.df
        except Exception as e:
            logger.error(f"Error loading file: {str(e)}")
            raise

    @abstractmethod
    def parse(self) -> List[Transaction]:
        """Parse file and return list of Transaction objects"""
        pass

    def _normalize_date(self, date_value, date_format: str = None) -> str:
        """
        Convert date to YYYYMMDD format for TallyPrime

        Args:
            date_value: Date string or datetime object
            date_format: Expected date format (e.g., '%Y-%m-%d')

        Returns:
            Date string in YYYYMMDD format
        """
        try:
            if pd.isna(date_value):
                return datetime.now().strftime('%Y%m%d')

            if isinstance(date_value, datetime):
                return date_value.strftime('%Y%m%d')

            # Try parsing with specified format
            if date_format:
                dt = datetime.strptime(str(date_value), date_format)
                return dt.strftime('%Y%m%d')

            # Try common formats
            for fmt in ['%Y-%m-%d', '%d-%m-%Y', '%d/%m/%Y', '%Y/%m/%d', '%d-%b-%Y']:
                try:
                    dt = datetime.strptime(str(date_value), fmt)
                    return dt.strftime('%Y%m%d')
                except ValueError:
                    continue

            # If all else fails, return today's date
            logger.warning(f"Could not parse date: {date_value}, using today's date")
            return datetime.now().strftime('%Y%m%d')

        except Exception as e:
            logger.warning(f"Date parsing error: {str(e)}, using today's date")
            return datetime.now().strftime('%Y%m%d')

    def _safe_float(self, value, default: float = 0.0) -> float:
        """Safely convert value to float"""
        try:
            if pd.isna(value):
                return default
            return float(value)
        except (ValueError, TypeError):
            return default


class RazorpayParser(BaseParser):
    """Parser for Razorpay payment exports"""

    COLUMN_MAPPING = {
        'txn_id': ['Payment ID', 'payment_id', 'Transaction ID'],
        'date': ['Created At', 'created_at', 'Date', 'Transaction Date'],
        'amount': ['Amount', 'amount', 'Gross Amount'],
        'customer_name': ['Customer Name', 'customer_name', 'Name'],
        'customer_email': ['Customer Email', 'customer_email', 'Email'],
        'payment_method': ['Method', 'method', 'Payment Method'],
        'fees': ['Fee', 'fee', 'Fees', 'Service Fee'],
        'tax': ['Tax', 'tax', 'GST'],
        'status': ['Status', 'status', 'Payment Status']
    }

    def parse(self) -> List[Transaction]:
        """Parse Razorpay export file"""
        self.load_file()
        transactions = []

        logger.info(f"Parsing Razorpay file with columns: {list(self.df.columns)}")

        # Find actual column names
        col_map = self._map_columns()

        for idx, row in self.df.iterrows():
            try:
                # Skip if status is failed/cancelled
                status = str(row.get(col_map.get('status', ''), 'success')).lower()
                if status in ['failed', 'cancelled']:
                    logger.debug(f"Skipping {status} transaction at row {idx}")
                    continue

                txn = Transaction(
                    txn_id=str(row[col_map['txn_id']]),
                    date=self._normalize_date(row[col_map['date']]),
                    amount=self._safe_float(row[col_map['amount']]) / 100,  # Razorpay uses paise
                    platform='Razorpay',
                    customer_name=str(row.get(col_map.get('customer_name', ''), '')),
                    payment_method=str(row.get(col_map.get('payment_method', ''), '')),
                    fees=self._safe_float(row.get(col_map.get('fees', ''), 0)) / 100,
                    tax=self._safe_float(row.get(col_map.get('tax', ''), 0)) / 100,
                    status=status
                )
                transactions.append(txn)

            except Exception as e:
                logger.error(f"Error parsing row {idx}: {str(e)}")
                continue

        logger.info(f"Parsed {len(transactions)} valid Razorpay transactions")
        return transactions

    def _map_columns(self) -> Dict[str, str]:
        """Map column names from file to standard names"""
        col_map = {}
        df_columns = list(self.df.columns)

        for standard_name, possible_names in self.COLUMN_MAPPING.items():
            for possible_name in possible_names:
                if possible_name in df_columns:
                    col_map[standard_name] = possible_name
                    break

        return col_map


class FlipkartParser(BaseParser):
    """Parser for Flipkart seller reports"""

    COLUMN_MAPPING = {
        'txn_id': ['Order ID', 'order_id', 'Order Item ID'],
        'date': ['Order Date', 'order_date', 'Created Date'],
        'amount': ['Item Price', 'item_price', 'Total Amount', 'Invoice Amount'],
        'customer_name': ['Customer Name', 'customer_name', 'Ship To Name'],
        'fees': ['Commission', 'commission', 'Total Fees', 'Marketplace Fee'],
        'tax': ['Tax', 'tax', 'GST'],
        'status': ['Status', 'status', 'Order Status']
    }

    def parse(self) -> List[Transaction]:
        """Parse Flipkart export file"""
        self.load_file()
        transactions = []

        logger.info(f"Parsing Flipkart file with columns: {list(self.df.columns)}")

        col_map = self._map_columns()

        for idx, row in self.df.iterrows():
            try:
                status = str(row.get(col_map.get('status', ''), 'delivered')).lower()

                # Skip cancelled/returned orders
                if status in ['cancelled', 'returned', 'refund']:
                    logger.debug(f"Skipping {status} order at row {idx}")
                    continue

                txn = Transaction(
                    txn_id=str(row[col_map['txn_id']]),
                    date=self._normalize_date(row[col_map['date']]),
                    amount=self._safe_float(row[col_map['amount']]),
                    platform='Flipkart',
                    customer_name=str(row.get(col_map.get('customer_name', ''), '')),
                    fees=self._safe_float(row.get(col_map.get('fees', ''), 0)),
                    tax=self._safe_float(row.get(col_map.get('tax', ''), 0)),
                    status=status
                )
                transactions.append(txn)

            except Exception as e:
                logger.error(f"Error parsing row {idx}: {str(e)}")
                continue

        logger.info(f"Parsed {len(transactions)} valid Flipkart transactions")
        return transactions

    def _map_columns(self) -> Dict[str, str]:
        """Map column names from file to standard names"""
        col_map = {}
        df_columns = list(self.df.columns)

        for standard_name, possible_names in self.COLUMN_MAPPING.items():
            for possible_name in possible_names:
                if possible_name in df_columns:
                    col_map[standard_name] = possible_name
                    break

        return col_map


class AmazonParser(BaseParser):
    """Parser for Amazon seller reports"""

    COLUMN_MAPPING = {
        'txn_id': ['order-id', 'Order ID', 'amazon-order-id'],
        'date': ['purchase-date', 'Order Date', 'shipment-date'],
        'amount': ['item-price', 'Item Price', 'principal', 'Principal'],
        'customer_name': ['buyer-name', 'Buyer Name', 'ship-city'],
        'fees': ['commission', 'Commission', 'amazon-fees'],
        'tax': ['tax-amount', 'Tax Amount', 'item-tax'],
        'status': ['order-status', 'Status', 'shipment-status']
    }

    def parse(self) -> List[Transaction]:
        """Parse Amazon export file"""
        self.load_file()
        transactions = []

        logger.info(f"Parsing Amazon file with columns: {list(self.df.columns)}")

        col_map = self._map_columns()

        for idx, row in self.df.iterrows():
            try:
                status = str(row.get(col_map.get('status', ''), 'shipped')).lower()

                # Skip cancelled orders
                if status in ['cancelled', 'pending']:
                    logger.debug(f"Skipping {status} order at row {idx}")
                    continue

                txn = Transaction(
                    txn_id=str(row[col_map['txn_id']]),
                    date=self._normalize_date(row[col_map['date']]),
                    amount=self._safe_float(row[col_map['amount']]),
                    platform='Amazon',
                    customer_name=str(row.get(col_map.get('customer_name', ''), '')),
                    fees=self._safe_float(row.get(col_map.get('fees', ''), 0)),
                    tax=self._safe_float(row.get(col_map.get('tax', ''), 0)),
                    status=status
                )
                transactions.append(txn)

            except Exception as e:
                logger.error(f"Error parsing row {idx}: {str(e)}")
                continue

        logger.info(f"Parsed {len(transactions)} valid Amazon transactions")
        return transactions

    def _map_columns(self) -> Dict[str, str]:
        """Map column names from file to standard names"""
        col_map = {}
        df_columns = list(self.df.columns)

        for standard_name, possible_names in self.COLUMN_MAPPING.items():
            for possible_name in possible_names:
                if possible_name in df_columns:
                    col_map[standard_name] = possible_name
                    break

        return col_map


class UnifiedParser:
    """Auto-detect platform and parse accordingly"""

    # Platform signatures - unique column patterns to identify platform
    PLATFORM_SIGNATURES = {
        'Razorpay': ['Payment ID', 'payment_id', 'Customer Email'],
        'Flipkart': ['Order Item ID', 'FSN', 'SKU'],
        'Amazon': ['amazon-order-id', 'order-id', 'asin']
    }

    def __init__(self, file_path: str):
        """
        Initialize unified parser

        Args:
            file_path: Path to transaction file
        """
        self.file_path = file_path

    def detect_platform(self) -> Optional[str]:
        """
        Auto-detect platform from file columns

        Returns:
            Platform name or None if not detected
        """
        try:
            # Load file to check columns
            if self.file_path.endswith('.csv'):
                df = pd.read_csv(self.file_path, nrows=0)
            else:
                df = pd.read_excel(self.file_path, nrows=0)

            columns = [col.lower() for col in df.columns]

            # Check signatures
            for platform, signatures in self.PLATFORM_SIGNATURES.items():
                for sig in signatures:
                    if sig.lower() in columns:
                        logger.info(f"Detected platform: {platform}")
                        return platform

            logger.warning("Could not auto-detect platform")
            return None

        except Exception as e:
            logger.error(f"Error detecting platform: {str(e)}")
            return None

    def parse(self, platform: Optional[str] = None) -> List[Transaction]:
        """
        Parse file with auto-detection or specified platform

        Args:
            platform: Platform name (Razorpay/Flipkart/Amazon) or None for auto-detect

        Returns:
            List of Transaction objects
        """
        if platform is None:
            platform = self.detect_platform()

        if platform is None:
            raise ValueError("Could not detect platform. Please specify platform manually.")

        # Select appropriate parser
        parser_map = {
            'Razorpay': RazorpayParser,
            'Flipkart': FlipkartParser,
            'Amazon': AmazonParser
        }

        parser_class = parser_map.get(platform)
        if parser_class is None:
            raise ValueError(f"Unsupported platform: {platform}")

        parser = parser_class(self.file_path)
        return parser.parse()
