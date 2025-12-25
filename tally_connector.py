"""
TallyPrime XML Connector for E-Commerce Integration
Handles XML-based communication with TallyPrime over HTTP
"""

import requests
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Optional, List, Dict
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tally_integration.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class Transaction:
    """Data class for transaction details"""
    txn_id: str
    date: str  # YYYYMMDD format
    amount: float
    platform: str
    customer_name: Optional[str] = None
    payment_method: Optional[str] = None
    fees: float = 0.0
    tax: float = 0.0
    status: str = 'success'
    narration: Optional[str] = None

    def get_net_amount(self) -> float:
        """Calculate net amount after fees"""
        return self.amount - self.fees


class TallyConnector:
    """Connector class for TallyPrime XML API communication"""

    def __init__(self, host: str = "localhost", port: int = 9000, company: str = ""):
        """
        Initialize Tally connector

        Args:
            host: TallyPrime server hostname
            port: TallyPrime HTTP server port (default: 9000)
            company: Company name in TallyPrime
        """
        self.host = host
        self.port = port
        self.company = company
        self.url = f"http://{host}:{port}"
        self.headers = {
            'Content-Type': 'text/xml; charset=UTF-8',
            'Cache-Control': 'no-cache'
        }

    def test_connection(self) -> bool:
        """Test connection to TallyPrime"""
        try:
            xml_request = """
            <ENVELOPE>
                <HEADER>
                    <TALLYREQUEST>Export</TALLYREQUEST>
                    <TYPE>Collection</TYPE>
                    <ID>List of Companies</ID>
                </HEADER>
                <BODY></BODY>
            </ENVELOPE>
            """
            response = requests.post(self.url, data=xml_request, headers=self.headers, timeout=5)

            if response.status_code == 200:
                logger.info(f"Successfully connected to TallyPrime at {self.url}")
                return True
            else:
                logger.error(f"Failed to connect: HTTP {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Connection error: {str(e)}")
            return False

    def create_ledger(self, name: str, parent: str, alias: Optional[str] = None) -> bool:
        """
        Create a ledger in TallyPrime

        Args:
            name: Ledger name
            parent: Parent group name
            alias: Optional alias for the ledger

        Returns:
            True if successful, False otherwise
        """
        alias_xml = f"<ALIAS>{alias}</ALIAS>" if alias else ""

        xml_request = f"""
        <ENVELOPE>
            <HEADER>
                <TALLYREQUEST>Import Data</TALLYREQUEST>
            </HEADER>
            <BODY>
                <IMPORTDATA>
                    <REQUESTDESC>
                        <REPORTNAME>All Masters</REPORTNAME>
                        <STATICVARIABLES>
                            <SVCURRENTCOMPANY>{self.company}</SVCURRENTCOMPANY>
                        </STATICVARIABLES>
                    </REQUESTDESC>
                    <REQUESTDATA>
                        <TALLYMESSAGE xmlns:UDF="TallyUDF">
                            <LEDGER NAME="{name}" ACTION="Create">
                                <NAME>{name}</NAME>
                                {alias_xml}
                                <PARENT>{parent}</PARENT>
                                <ISBILLWISEON>No</ISBILLWISEON>
                                <ISCOSTCENTRESON>No</ISCOSTCENTRESON>
                            </LEDGER>
                        </TALLYMESSAGE>
                    </REQUESTDATA>
                </IMPORTDATA>
            </BODY>
        </ENVELOPE>
        """

        try:
            response = requests.post(self.url, data=xml_request, headers=self.headers, timeout=10)
            if response.status_code == 200:
                result = self._parse_response(response.text)
                if result['created'] > 0:
                    logger.info(f"Ledger '{name}' created successfully")
                    return True
                else:
                    logger.warning(f"Ledger '{name}' may already exist or creation failed")
                    return False
            else:
                logger.error(f"Failed to create ledger: HTTP {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Error creating ledger '{name}': {str(e)}")
            return False

    def create_sales_voucher(self, transaction: Transaction) -> bool:
        """
        Create a sales voucher in TallyPrime

        Args:
            transaction: Transaction object with details

        Returns:
            True if successful, False otherwise
        """
        # Determine ledger names based on platform
        platform_ledger = f"{transaction.platform} Sales"
        settlement_ledger = f"{transaction.platform} Settlement"

        # Calculate amounts
        gross_amount = transaction.amount
        fees_amount = transaction.fees
        net_amount = transaction.get_net_amount()

        # Build narration
        narration = transaction.narration or f"{transaction.platform} Transaction {transaction.txn_id}"
        if transaction.customer_name:
            narration += f" - {transaction.customer_name}"

        xml_request = f"""
        <ENVELOPE>
            <HEADER>
                <TALLYREQUEST>Import Data</TALLYREQUEST>
            </HEADER>
            <BODY>
                <IMPORTDATA>
                    <REQUESTDESC>
                        <REPORTNAME>Vouchers</REPORTNAME>
                        <STATICVARIABLES>
                            <SVCURRENTCOMPANY>{self.company}</SVCURRENTCOMPANY>
                        </STATICVARIABLES>
                    </REQUESTDESC>
                    <REQUESTDATA>
                        <TALLYMESSAGE xmlns:UDF="TallyUDF">
                            <VOUCHER VCHTYPE="Sales" ACTION="Create">
                                <DATE>{transaction.date}</DATE>
                                <VOUCHERTYPENAME>Sales</VOUCHERTYPENAME>
                                <VOUCHERNUMBER>{transaction.txn_id}</VOUCHERNUMBER>
                                <PERSISTEDVIEW>Accounting Voucher View</PERSISTEDVIEW>
                                <NARRATION>{narration}</NARRATION>

                                <!-- Debit: Settlement Account (what we receive) -->
                                <ALLLEDGERENTRIES.LIST>
                                    <LEDGERNAME>{settlement_ledger}</LEDGERNAME>
                                    <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
                                    <AMOUNT>{-net_amount:.2f}</AMOUNT>
                                </ALLLEDGERENTRIES.LIST>

                                <!-- Debit: Fees (if applicable) -->
                                {"" if fees_amount == 0 else f'''
                                <ALLLEDGERENTRIES.LIST>
                                    <LEDGERNAME>{transaction.platform} Fees</LEDGERNAME>
                                    <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
                                    <AMOUNT>{-fees_amount:.2f}</AMOUNT>
                                </ALLLEDGERENTRIES.LIST>
                                '''}

                                <!-- Credit: Sales Account -->
                                <ALLLEDGERENTRIES.LIST>
                                    <LEDGERNAME>{platform_ledger}</LEDGERNAME>
                                    <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
                                    <AMOUNT>{gross_amount:.2f}</AMOUNT>
                                </ALLLEDGERENTRIES.LIST>
                            </VOUCHER>
                        </TALLYMESSAGE>
                    </REQUESTDATA>
                </IMPORTDATA>
            </BODY>
        </ENVELOPE>
        """

        try:
            response = requests.post(self.url, data=xml_request, headers=self.headers, timeout=10)
            if response.status_code == 200:
                result = self._parse_response(response.text)
                if result['created'] > 0:
                    logger.info(f"Sales voucher created: {transaction.txn_id}")
                    return True
                else:
                    logger.error(f"Failed to create voucher {transaction.txn_id}: {result}")
                    return False
            else:
                logger.error(f"HTTP error creating voucher: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Error creating voucher {transaction.txn_id}: {str(e)}")
            return False

    def bulk_import_transactions(self, transactions: List[Transaction], batch_size: int = 100) -> Dict:
        """
        Import multiple transactions in batches

        Args:
            transactions: List of Transaction objects
            batch_size: Number of transactions per batch

        Returns:
            Dictionary with import statistics
        """
        stats = {'total': len(transactions), 'success': 0, 'failed': 0, 'errors': []}

        logger.info(f"Starting bulk import of {len(transactions)} transactions")

        for i in range(0, len(transactions), batch_size):
            batch = transactions[i:i + batch_size]
            logger.info(f"Processing batch {i//batch_size + 1} ({len(batch)} transactions)")

            for txn in batch:
                if txn.status.lower() in ['failed', 'cancelled', 'refunded']:
                    logger.info(f"Skipping {txn.status} transaction: {txn.txn_id}")
                    continue

                success = self.create_sales_voucher(txn)
                if success:
                    stats['success'] += 1
                else:
                    stats['failed'] += 1
                    stats['errors'].append(txn.txn_id)

        logger.info(f"Bulk import complete: {stats['success']} success, {stats['failed']} failed")
        return stats

    def create_platform_ledgers(self, platforms: List[str]) -> bool:
        """
        Create standard ledgers for e-commerce platforms

        Args:
            platforms: List of platform names (e.g., ['Razorpay', 'Amazon', 'Flipkart'])

        Returns:
            True if all ledgers created successfully
        """
        success = True

        for platform in platforms:
            # Sales ledger under Sales Accounts
            success &= self.create_ledger(
                name=f"{platform} Sales",
                parent="Sales Accounts"
            )

            # Settlement ledger under Bank Accounts
            success &= self.create_ledger(
                name=f"{platform} Settlement",
                parent="Bank Accounts"
            )

            # Fees ledger under Indirect Expenses
            success &= self.create_ledger(
                name=f"{platform} Fees",
                parent="Indirect Expenses"
            )

        return success

    def _parse_response(self, xml_response: str) -> Dict:
        """
        Parse TallyPrime XML response

        Args:
            xml_response: XML response string

        Returns:
            Dictionary with response statistics
        """
        try:
            root = ET.fromstring(xml_response)

            # Try to find RESPONSE tag
            response_elem = root.find('.//RESPONSE')
            if response_elem is None:
                return {'created': 0, 'altered': 0, 'deleted': 0, 'errors': 0}

            return {
                'created': int(response_elem.findtext('CREATED', '0')),
                'altered': int(response_elem.findtext('ALTERED', '0')),
                'deleted': int(response_elem.findtext('DELETED', '0')),
                'errors': int(response_elem.findtext('ERRORS', '0')),
                'ignored': int(response_elem.findtext('IGNORED', '0'))
            }
        except Exception as e:
            logger.error(f"Error parsing response: {str(e)}")
            return {'created': 0, 'altered': 0, 'deleted': 0, 'errors': 1}
