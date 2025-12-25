# Quick Start Guide

Get up and running with TallyPrime E-Commerce Integration in 5 minutes.

## Prerequisites

- TallyPrime installed and running
- Python 3.8+ installed
- A company loaded in TallyPrime

## Step 1: Enable TallyPrime HTTP Server

1. Open TallyPrime
2. Load your company
3. Press **F1** (Help)
4. Go to **Settings** → **Advanced Configuration**
5. Enable **HTTP Server**
6. Note the port number (default: 9000)
7. Press **Ctrl+A** to accept

## Step 2: Install Dependencies

**On macOS/Linux:**
```bash
./setup.sh
```

**On Windows:**
```cmd
setup.bat
```

**Or manually:**
```bash
pip install -r requirements.txt
```

## Step 3: Test Connection

```bash
python main.py --test
```

You should see:
```
Testing TallyPrime connection...
Connection successful!
```

If connection fails, check:
- TallyPrime is running
- HTTP Server is enabled
- Port number is correct (default: 9000)

## Step 4: Setup Ledgers

Replace "Your Company Name" with your actual company name in TallyPrime:

```bash
python main.py --setup-ledgers --company "Your Company Name"
```

This creates:
- Razorpay Sales, Settlement, and Fees ledgers
- Flipkart Sales, Settlement, and Fees ledgers
- Amazon Sales, Settlement, and Fees ledgers

## Step 5: Import Transactions

**Test with sample data:**
```bash
python main.py --file sample_razorpay.csv --company "Your Company Name"
```

**Import your own data:**
```bash
python main.py --file your_transactions.xlsx --company "Your Company Name"
```

**Multiple files:**
```bash
python main.py --file razorpay.xlsx amazon.csv flipkart.xlsx --company "Your Company Name"
```

## Step 6: Verify in TallyPrime

1. Open TallyPrime
2. Go to **Gateway of Tally** → **Display** → **Daybook**
3. You should see the imported sales vouchers
4. Check ledgers: **Gateway of Tally** → **Display** → **Account Books** → **Ledgers**

## Common Commands

**Dry run (test parsing without importing):**
```bash
python main.py --file data.xlsx --dry-run
```

**Bulk import (faster for large files):**
```bash
python main.py --file data.xlsx --bulk --company "Your Company Name"
```

**Verbose output:**
```bash
python main.py --file data.xlsx --company "Your Company Name" --verbose
```

**Specify platform manually:**
```bash
python main.py --file data.xlsx --platform Razorpay --company "Your Company Name"
```

## Troubleshooting

**"Connection failed"**
- Ensure TallyPrime is running
- Check HTTP Server is enabled (F1 → Settings → Advanced Configuration)
- Verify port number (default: 9000)

**"Ledger DESC not found"**
- Run `--setup-ledgers` first
- Check company name is exactly as it appears in Tally

**"No transactions found"**
- Use `--dry-run` to test file parsing
- Check file format (Excel/CSV)
- Verify column names match expected format

**For detailed logs:**
```bash
cat tally_integration.log
```

## File Format Examples

### Razorpay
Columns: Payment ID, Created At, Amount, Customer Name, Fee, Status

### Flipkart
Columns: Order ID, Order Date, Item Price, Customer Name, Commission, Status

### Amazon
Columns: order-id, purchase-date, item-price, buyer-name, commission, order-status

See README.md for detailed column mappings.

## Next Steps

- Read the full [README.md](README.md) for advanced features
- Customize parsers for your specific file formats
- Add new platforms (Shopify, PayTM, etc.)
- Set up automated imports

## Support

For issues:
1. Check `tally_integration.log`
2. Run with `--verbose` flag
3. See README.md troubleshooting section

Happy importing!
