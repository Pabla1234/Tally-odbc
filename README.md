# TallyPrime E-Commerce Integration

A Python-based integration tool to import e-commerce transactions from Razorpay, Flipkart, and Amazon into TallyPrime accounting software using XML over HTTP.

## Features

- **Multi-Platform Support**: Import transactions from Razorpay, Flipkart, and Amazon
- **Auto-Detection**: Automatically detects platform from file structure
- **Flexible Parsing**: Handles various column naming conventions
- **Bulk Import**: Efficient batch processing for large datasets
- **Error Handling**: Comprehensive logging and error reporting
- **Dry Run Mode**: Test parsing without importing to Tally
- **Automated Ledger Setup**: Creates required ledgers automatically

## Prerequisites

1. **TallyPrime** installed and running
2. **HTTP Server enabled** in TallyPrime
   - Press F1 (Help) → Settings → Advanced Configuration
   - Enable "HTTP Server"
   - Note the port number (default: 9000)
3. **Python 3.8+** installed
4. A company loaded in TallyPrime

## Installation

1. Clone or download this repository:
```bash
cd "Tally ODBC"
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

### 1. Test Connection

First, verify TallyPrime is accessible:

```bash
python main.py --test --host localhost --port 9000
```

Expected output:
```
Testing TallyPrime connection...
Host: localhost
Port: 9000
URL: http://localhost:9000
Connection successful!
```

### 2. Setup Ledgers

Create required ledgers for platforms:

```bash
python main.py --setup-ledgers --company "Your Company Name"
```

This creates:
- Sales ledgers (e.g., "Razorpay Sales", "Amazon Sales")
- Settlement ledgers (e.g., "Razorpay Settlement")
- Fee ledgers (e.g., "Razorpay Fees")

### 3. Import Transactions

Import transaction files:

```bash
python main.py --file razorpay.xlsx --company "Your Company Name"
```

Multiple files:
```bash
python main.py --file razorpay.xlsx amazon.csv flipkart.xlsx --company "Your Company Name"
```

## Usage

### Basic Commands

**Test connection:**
```bash
python main.py --test
```

**Setup ledgers for all platforms:**
```bash
python main.py --setup-ledgers --company "My Company"
```

**Setup ledgers for specific platform:**
```bash
python main.py --setup-ledgers --platform Razorpay --company "My Company"
```

**Import with auto-detection:**
```bash
python main.py --file transactions.xlsx --company "My Company"
```

**Import with manual platform specification:**
```bash
python main.py --file data.xlsx --platform Razorpay --company "My Company"
```

**Dry run (parse without importing):**
```bash
python main.py --file data.xlsx --dry-run
```

**Bulk import mode:**
```bash
python main.py --file data.xlsx --bulk --batch-size 100 --company "My Company"
```

**Verbose logging:**
```bash
python main.py --file data.xlsx --company "My Company" --verbose
```

### Command-Line Options

| Option | Description |
|--------|-------------|
| `--host` | TallyPrime host (default: localhost) |
| `--port` | TallyPrime HTTP port (default: 9000) |
| `--company` | Company name in TallyPrime (required for import) |
| `--file`, `-f` | Transaction file(s) to import (Excel/CSV) |
| `--platform` | Platform name: Razorpay, Flipkart, or Amazon |
| `--test` | Test TallyPrime connection |
| `--setup-ledgers` | Create platform ledgers |
| `--dry-run` | Parse files without importing |
| `--bulk` | Use bulk import mode |
| `--batch-size` | Batch size for bulk import (default: 100) |
| `--verbose`, `-v` | Verbose logging |

## Supported File Formats

### Razorpay

Expected columns (flexible naming):
- Payment ID / Transaction ID
- Created At / Date
- Amount
- Customer Name / Name
- Customer Email
- Method / Payment Method
- Fee / Fees
- Status

### Flipkart

Expected columns:
- Order ID / Order Item ID
- Order Date
- Item Price / Invoice Amount
- Customer Name / Ship To Name
- Commission / Total Fees
- Tax / GST
- Status / Order Status

### Amazon

Expected columns:
- order-id / Order ID / amazon-order-id
- purchase-date / Order Date
- item-price / Principal
- buyer-name / Buyer Name
- commission / amazon-fees
- tax-amount / item-tax
- order-status / Status

## How It Works

### Transaction Flow

1. **Parse**: Reads Excel/CSV files and detects platform
2. **Validate**: Filters out failed/cancelled transactions
3. **Transform**: Converts to TallyPrime XML format
4. **Import**: Sends HTTP POST requests to TallyPrime
5. **Report**: Provides success/failure summary

### Accounting Entry Structure

For each transaction, a Sales voucher is created:

**Debit Entries:**
- Platform Settlement Account (Net amount received)
- Platform Fees Account (Transaction fees)

**Credit Entry:**
- Platform Sales Account (Gross sales amount)

Example for a Razorpay transaction of ₹1000 with ₹20 fees:
```
Debit:  Razorpay Settlement  ₹980
Debit:  Razorpay Fees        ₹20
Credit: Razorpay Sales       ₹1000
```

## File Structure

```
Tally ODBC/
├── main.py              # CLI application
├── tally_connector.py   # TallyPrime XML communication
├── data_parsers.py      # Platform-specific parsers
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── tally_integration.log  # Generated log file
```

## Troubleshooting

### Connection Issues

**Error: "Connection failed"**

Check:
1. Is TallyPrime running?
2. Is HTTP Server enabled in TallyPrime?
   - F1 → Settings → Advanced Configuration → Enable HTTP Server
3. Is the port correct? (default: 9000)
4. Is a company loaded in Tally?
5. Firewall blocking port 9000?

Test with curl:
```bash
curl -X POST http://localhost:9000 -H "Content-Type: text/xml" \
  -d '<ENVELOPE><HEADER><TALLYREQUEST>Export</TALLYREQUEST><TYPE>COLLECTION</TYPE><ID>List of Companies</ID></HEADER><BODY></BODY></ENVELOPE>'
```

### Import Errors

**Error: "Voucher totals do not match"**
- Ensure debits equal credits in voucher
- Check amount calculations in code

**Error: "Ledger DESC not found"**
- Run `--setup-ledgers` first to create required ledgers
- Verify company name is correct

**Error: "Invalid date format"**
- Dates should be in YYYYMMDD format
- Parser automatically converts common formats

### Parsing Issues

**No transactions found in file:**
1. Check file format (Excel/CSV)
2. Verify column names match expected patterns
3. Run with `--verbose` to see column mapping
4. Use `--dry-run` to test parsing

**Platform not detected:**
- Use `--platform` to specify manually
- Check column names match platform signatures
- Review `data_parsers.py` PLATFORM_SIGNATURES

## Logs

Detailed logs are written to `tally_integration.log`:

```bash
# View recent logs
tail -f tally_integration.log

# Search for errors
grep ERROR tally_integration.log

# View specific transaction
grep "txn_12345" tally_integration.log
```

## Customization

### Adding a New Platform

1. Create parser class in `data_parsers.py`:
```python
class ShopifyParser(BaseParser):
    COLUMN_MAPPING = {
        'txn_id': ['Order ID', 'order_id'],
        'date': ['Created At', 'order_date'],
        'amount': ['Total', 'total_price'],
        # ... more mappings
    }

    def parse(self) -> List[Transaction]:
        # Implementation
        pass
```

2. Add to `UnifiedParser.PLATFORM_SIGNATURES`:
```python
PLATFORM_SIGNATURES = {
    # ... existing platforms
    'Shopify': ['Order ID', 'Line Item Name', 'Vendor']
}
```

3. Create ledgers:
```python
connector.create_platform_ledgers(['Shopify'])
```

### Custom Voucher Types

Modify `tally_connector.py` to add new voucher types:
```python
def create_purchase_voucher(self, transaction: Transaction) -> bool:
    # Implementation for purchase vouchers
    pass
```

## Best Practices

1. **Always test first**: Use `--test` and `--dry-run` before actual imports
2. **Setup ledgers once**: Run `--setup-ledgers` before first import
3. **Backup Tally data**: Take a backup before bulk imports
4. **Use bulk mode**: For >10 transactions, use `--bulk` for better performance
5. **Check logs**: Review `tally_integration.log` after imports
6. **Validate amounts**: Verify sample transactions in Tally
7. **Handle duplicates**: Import same file twice may create duplicates

## Security Notes

- TallyPrime HTTP API has no authentication by default
- Restrict access to port 9000 in production
- Don't expose TallyPrime port to public internet
- Keep transaction files secure (contains customer data)

## Performance

- **Single mode**: ~1-2 transactions per second
- **Bulk mode**: ~10-20 transactions per second
- Large files (1000+ transactions): Use `--bulk` mode
- Recommended batch size: 100-200 transactions

## License

This project is provided as-is for educational and commercial use.

## Support

For issues and questions:
1. Check `tally_integration.log` for detailed errors
2. Enable verbose mode: `--verbose`
3. Review this README troubleshooting section
4. Check TallyPrime HTTP API documentation

## Version

Version: 1.0.0
Last Updated: 2025-01-30

## Changelog

### v1.0.0 (2025-01-30)
- Initial release
- Support for Razorpay, Flipkart, Amazon
- Auto-detection of platforms
- Bulk import mode
- Comprehensive logging
- CLI interface
