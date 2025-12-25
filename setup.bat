@echo off
REM TallyPrime E-Commerce Integration Setup Script for Windows

echo ======================================
echo TallyPrime Integration Setup
echo ======================================
echo.

REM Check Python version
echo Checking Python version...
python --version
echo.

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo.
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo.
echo Installing dependencies...
pip install -r requirements.txt

REM Check installation
echo.
echo Verifying installation...
python -c "import pandas; import requests; print('✓ All dependencies installed successfully')"

REM Create directories
echo.
echo Creating directories...
if not exist data mkdir data
if not exist logs mkdir logs

echo.
echo ======================================
echo Setup Complete!
echo ======================================
echo.
echo Next steps:
echo 1. Activate virtual environment: venv\Scripts\activate.bat
echo 2. Configure TallyPrime HTTP server (F1 ^> Settings ^> Advanced Configuration)
echo 3. Test connection: python main.py --test
echo 4. Setup ledgers: python main.py --setup-ledgers --company "Your Company"
echo 5. Import data: python main.py --file sample_razorpay.csv --company "Your Company"
echo.
echo For help: python main.py --help
echo.
pause
