#!/usr/bin/env python3
"""
TallyPrime E-Commerce Integration CLI
Main entry point for importing e-commerce transactions into TallyPrime
"""

import argparse
import sys
import logging
from typing import List
from pathlib import Path

from tally_connector import TallyConnector
from data_parsers import UnifiedParser

logger = logging.getLogger(__name__)


def setup_ledgers(connector: TallyConnector, platforms: List[str]) -> bool:
    """
    Setup required ledgers for platforms

    Args:
        connector: TallyConnector instance
        platforms: List of platform names

    Returns:
        True if successful
    """
    print("\nSetting up platform ledgers...")
    print("-" * 50)

    success = connector.create_platform_ledgers(platforms)

    if success:
        print(f"Successfully created ledgers for: {', '.join(platforms)}")
    else:
        print("Some ledgers may already exist or creation failed. Check logs.")

    return success


def test_connection(connector: TallyConnector) -> bool:
    """
    Test TallyPrime connection

    Args:
        connector: TallyConnector instance

    Returns:
        True if connection successful
    """
    print("\nTesting TallyPrime connection...")
    print("-" * 50)
    print(f"Host: {connector.host}")
    print(f"Port: {connector.port}")
    print(f"URL: {connector.url}")

    if connector.test_connection():
        print("Connection successful!")
        return True
    else:
        print("Connection failed. Please check:")
        print("  1. TallyPrime is running")
        print("  2. HTTP Server is enabled (F1 > Settings > Advanced Configuration)")
        print("  3. Correct host and port")
        print("  4. A company is loaded in Tally")
        return False


def process_file(file_path: str, connector: TallyConnector, platform: str = None,
                 dry_run: bool = False, bulk: bool = False, batch_size: int = 100) -> dict:
    """
    Process a transaction file

    Args:
        file_path: Path to transaction file
        connector: TallyConnector instance
        platform: Platform name (None for auto-detect)
        dry_run: If True, parse only without importing
        bulk: Use bulk import mode
        batch_size: Batch size for bulk import

    Returns:
        Dictionary with processing statistics
    """
    print(f"\nProcessing file: {file_path}")
    print("-" * 50)

    # Parse file
    try:
        parser = UnifiedParser(file_path)
        transactions = parser.parse(platform)

        if not transactions:
            print("No valid transactions found in file")
            return {'total': 0, 'success': 0, 'failed': 0}

        print(f"Found {len(transactions)} transactions")

        if dry_run:
            print("\nDry run mode - no data will be imported")
            print(f"Would import {len(transactions)} transactions")
            # Show sample
            if transactions:
                sample = transactions[0]
                print(f"\nSample transaction:")
                print(f"  ID: {sample.txn_id}")
                print(f"  Date: {sample.date}")
                print(f"  Amount: {sample.amount}")
                print(f"  Platform: {sample.platform}")
                print(f"  Fees: {sample.fees}")
                print(f"  Net: {sample.get_net_amount()}")
            return {'total': len(transactions), 'success': 0, 'failed': 0}

        # Import transactions
        if bulk:
            print(f"Using bulk import mode (batch size: {batch_size})")
            stats = connector.bulk_import_transactions(transactions, batch_size)
        else:
            print("Using single transaction mode")
            stats = {'total': len(transactions), 'success': 0, 'failed': 0, 'errors': []}

            for txn in transactions:
                if connector.create_sales_voucher(txn):
                    stats['success'] += 1
                else:
                    stats['failed'] += 1
                    stats['errors'].append(txn.txn_id)

        return stats

    except Exception as e:
        logger.error(f"Error processing file: {str(e)}")
        print(f"Error: {str(e)}")
        return {'total': 0, 'success': 0, 'failed': 0}


def print_summary(stats_list: List[dict], files: List[str]):
    """
    Print summary of all imports

    Args:
        stats_list: List of statistics dictionaries
        files: List of file names
    """
    print("\n" + "=" * 60)
    print("IMPORT SUMMARY")
    print("=" * 60)

    total_all = sum(s['total'] for s in stats_list)
    success_all = sum(s['success'] for s in stats_list)
    failed_all = sum(s['failed'] for s in stats_list)

    for file_path, stats in zip(files, stats_list):
        print(f"\nFile: {Path(file_path).name}")
        print(f"  Total: {stats['total']}")
        print(f"  Success: {stats['success']}")
        print(f"  Failed: {stats['failed']}")

        if stats.get('errors'):
            print(f"  Failed IDs: {', '.join(stats['errors'][:5])}")
            if len(stats['errors']) > 5:
                print(f"    ... and {len(stats['errors']) - 5} more")

    print("\n" + "-" * 60)
    print(f"OVERALL TOTALS:")
    print(f"  Total Transactions: {total_all}")
    print(f"  Successfully Imported: {success_all}")
    print(f"  Failed: {failed_all}")
    print(f"  Success Rate: {(success_all/total_all*100) if total_all > 0 else 0:.1f}%")
    print("=" * 60)

    print("\nCheck 'tally_integration.log' for detailed logs")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='TallyPrime E-Commerce Integration Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test connection
  python main.py --test --host localhost --port 9000

  # Setup ledgers
  python main.py --setup-ledgers --company "My Company"

  # Process files (auto-detect platform)
  python main.py --file razorpay.xlsx amazon.csv --company "My Company"

  # Specify platform manually
  python main.py --file data.xlsx --platform Razorpay --company "My Company"

  # Dry run (parse only, don't import)
  python main.py --file data.xlsx --dry-run

  # Bulk import mode
  python main.py --file data.xlsx --bulk --batch-size 100 --company "My Company"
        """
    )

    # Connection settings
    parser.add_argument('--host', default='localhost', help='TallyPrime host (default: localhost)')
    parser.add_argument('--port', type=int, default=9000, help='TallyPrime HTTP port (default: 9000)')
    parser.add_argument('--company', help='Company name in TallyPrime (required for import)')

    # File processing
    parser.add_argument('--file', '-f', nargs='+', help='Transaction file(s) to import (Excel/CSV)')
    parser.add_argument('--platform', choices=['Razorpay', 'Flipkart', 'Amazon'],
                        help='Platform name (auto-detect if not specified)')

    # Modes
    parser.add_argument('--test', action='store_true', help='Test TallyPrime connection')
    parser.add_argument('--setup-ledgers', action='store_true', help='Create platform ledgers')
    parser.add_argument('--dry-run', action='store_true', help='Parse files without importing')

    # Bulk import options
    parser.add_argument('--bulk', action='store_true', help='Use bulk import mode')
    parser.add_argument('--batch-size', type=int, default=100, help='Batch size for bulk import (default: 100)')

    # Logging
    parser.add_argument('--verbose', '-v', action='store_true', help='Verbose logging')

    args = parser.parse_args()

    # Configure logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Print header
    print("=" * 60)
    print("TallyPrime E-Commerce Integration")
    print("=" * 60)

    # Initialize connector
    connector = TallyConnector(
        host=args.host,
        port=args.port,
        company=args.company or ""
    )

    # Test mode
    if args.test:
        success = test_connection(connector)
        sys.exit(0 if success else 1)

    # Setup ledgers mode
    if args.setup_ledgers:
        if not args.company:
            print("Error: --company is required for ledger setup")
            sys.exit(1)

        platforms = ['Razorpay', 'Flipkart', 'Amazon']
        if args.platform:
            platforms = [args.platform]

        success = setup_ledgers(connector, platforms)
        sys.exit(0 if success else 1)

    # File processing mode
    if args.file:
        if not args.company and not args.dry_run:
            print("Error: --company is required for importing (or use --dry-run)")
            sys.exit(1)

        # Verify files exist
        for file_path in args.file:
            if not Path(file_path).exists():
                print(f"Error: File not found: {file_path}")
                sys.exit(1)

        # Process each file
        stats_list = []
        for file_path in args.file:
            stats = process_file(
                file_path=file_path,
                connector=connector,
                platform=args.platform,
                dry_run=args.dry_run,
                bulk=args.bulk,
                batch_size=args.batch_size
            )
            stats_list.append(stats)

        # Print summary
        if stats_list:
            print_summary(stats_list, args.file)

        # Exit with success if all imports succeeded
        total_failed = sum(s['failed'] for s in stats_list)
        sys.exit(0 if total_failed == 0 else 1)

    # No action specified
    parser.print_help()
    sys.exit(1)


if __name__ == '__main__':
    main()
