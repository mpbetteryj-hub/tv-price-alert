# TradingView Stock Alert System

A Python script that monitors your TradingView watchlist and sends alerts when stocks increase by more than 4% at specified times (5:00 PM, 9:30 PM, and 10:30 PM).

## Features

- ✅ Monitors multiple stocks from your watchlist
- ✅ Checks for 4%+ price increases
- ✅ Scheduled checks at 5:00 PM, 9:30 PM, and 10:30 PM
- ✅ Windows desktop notifications
- ✅ iPhone notifications via Pushover
- ✅ Email notifications (optional)

## Installation

1. **Install Python 3.7+** (if not already installed)

2. **Install required packages:**
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

1. **Edit `config.json`** with your settings:

   ```json
   {
       "watchlist_url": "",  // Optional: TradingView watchlist URL
       "stocks": ["AAPL", "MSFT", "GOOGL"],  // List of stock symbols
       "threshold_percent": 4.0,  // Alert threshold (default: 4%)
       "check_times": ["17:00", "21:30", "22:30"],  // Times to check (24-hour format)
       "notification": {
           "windows": true,  // Enable Windows notifications
           "pushover": {
               "enabled": false,
               "user_key": "",  // Get from pushover.net
               "api_token": ""  // Get from pushover.net
           },
           "email": {
               "enabled": false,
               "smtp_server": "smtp.gmail.com",
               "smtp_port": 587,
               "email": "your-email@gmail.com",
               "password": "your-app-password",
               "to_email": "recipient@example.com"
           }
       }
   }
   ```

2. **Add your stock symbols:**
   - Option 1: Manually add stock symbols to the `stocks` array in `config.json`
   - Option 2: Export your TradingView watchlist and add symbols manually

## Setting Up Notifications

### Windows Desktop Notifications
- Already enabled by default (`"windows": true`)
- No additional setup required

### iPhone Notifications (Pushover)

1. **Create a Pushover account:**
   - Go to https://pushover.net
   - Sign up for a free account
   - Install the Pushover app on your iPhone

2. **Get your credentials:**
   - User Key: Found on your Pushover dashboard
   - API Token: Create a new application to get an API token

3. **Update `config.json`:**
   ```json
   "pushover": {
       "enabled": true,
       "user_key": "your-user-key",
       "api_token": "your-api-token"
   }
   ```

### Email Notifications

1. **For Gmail:**
   - Enable 2-factor authentication
   - Generate an App Password: https://myaccount.google.com/apppasswords
   - Use the app password (not your regular password)

2. **Update `config.json`:**
   ```json
   "email": {
       "enabled": true,
       "smtp_server": "smtp.gmail.com",
       "smtp_port": 587,
       "email": "your-email@gmail.com",
       "password": "your-app-password",
       "to_email": "recipient@example.com"
   }
   ```

## Usage

### Test the script (run immediately):
```bash
python stock_alert.py --test
```
or
```bash
python stock_alert.py -t
```

This will run a check immediately without waiting for scheduled times. Useful for testing your configuration.

### Run the script normally:
```bash
python stock_alert.py
```

The script will:
- Load your stock list from `config.json`
- Schedule checks at the specified times (5:00 PM, 9:30 PM, 10:30 PM)
- Run continuously and check at those times
- Send notifications when stocks exceed the threshold

### Running as a Background Service (Windows)

To run the script continuously in the background:

1. **Create a batch file** (`run_stock_alert.bat`):
   ```batch
   @echo off
   cd /d "%~dp0"
   python stock_alert.py
   ```

2. **Use Windows Task Scheduler:**
   - Open Task Scheduler
   - Create Basic Task
   - Set trigger: "When the computer starts"
   - Set action: "Start a program"
   - Program: `pythonw.exe` (runs without console window)
   - Arguments: `stock_alert.py`
   - Start in: Your project directory

## Stock Symbols Format

Use standard ticker symbols:
- US stocks: `AAPL`, `MSFT`, `GOOGL`
- Include exchange prefix if needed: `TSLA`, `NVDA`
- International stocks: Use Yahoo Finance format (e.g., `TSM` for Taiwan Semiconductor)

## Troubleshooting

### No notifications received
- Check `stock_alert.log` for errors
- Verify stock symbols are correct
- Ensure notification settings are enabled in `config.json`

### Script stops running
- Check the log file for errors
- Ensure Python is running continuously
- Consider using Task Scheduler for automatic restarts

### TradingView watchlist not loading
- TradingView doesn't provide a public API
- Manually add stock symbols to `config.json`
- Or export your watchlist and parse it manually

## Logs

All activity is logged to `stock_alert.log` in the same directory.

## Notes

- The script compares current price to the previous day's closing price
- Times are in 24-hour format (17:00 = 5:00 PM)
- The script must be running continuously for scheduled checks to work
- Stock data is fetched from Yahoo Finance via the `yfinance` library

## License

Free to use and modify for personal use.
