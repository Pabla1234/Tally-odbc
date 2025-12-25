#!/bin/bash

# TallyPrime E-Commerce Integration Setup Script

echo "======================================"
echo "TallyPrime Integration Setup"
echo "======================================"
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $python_version"

# Create virtual environment
echo ""
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt

# Check installation
echo ""
echo "Verifying installation..."
python3 -c "import pandas; import requests; print('✓ All dependencies installed successfully')"

# Create directories
echo ""
echo "Creating directories..."
mkdir -p data
mkdir -p logs

echo ""
echo "======================================"
echo "Setup Complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo "1. Activate virtual environment: source venv/bin/activate"
echo "2. Configure TallyPrime HTTP server (F1 > Settings > Advanced Configuration)"
echo "3. Test connection: python main.py --test"
echo "4. Setup ledgers: python main.py --setup-ledgers --company 'Your Company'"
echo "5. Import data: python main.py --file sample_razorpay.csv --company 'Your Company'"
echo ""
echo "For help: python main.py --help"
echo ""
