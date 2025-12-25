"""
Configuration Example for TallyPrime Integration
Copy this file to config.py and update with your settings
"""

# TallyPrime Connection Settings
TALLY_HOST = "localhost"
TALLY_PORT = 9000
COMPANY_NAME = "Your Company Name"

# Platform Settings
PLATFORMS = ['Razorpay', 'Flipkart', 'Amazon']

# Import Settings
BULK_IMPORT = True
BATCH_SIZE = 100

# File Paths
DATA_DIRECTORY = "./data"
LOG_DIRECTORY = "./logs"

# Ledger Mappings (customize if needed)
LEDGER_MAPPINGS = {
    'Razorpay': {
        'sales': 'Razorpay Sales',
        'settlement': 'Razorpay Settlement',
        'fees': 'Razorpay Fees'
    },
    'Flipkart': {
        'sales': 'Flipkart Sales',
        'settlement': 'Flipkart Settlement',
        'fees': 'Flipkart Commission'
    },
    'Amazon': {
        'sales': 'Amazon Sales',
        'settlement': 'Amazon Settlement',
        'fees': 'Amazon Fees'
    }
}

# Transaction Filters
SKIP_STATUSES = ['failed', 'cancelled', 'refunded']
MINIMUM_AMOUNT = 0  # Minimum transaction amount to import

# Date Format
DATE_FORMAT = '%Y-%m-%d'  # Adjust based on your data files

# Logging
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR
LOG_FILE = 'tally_integration.log'
