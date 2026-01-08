# Quick Start Guide

Get up and running in 5 minutes!

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Configure Your Stocks

Edit `config.json` and add your stock symbols:

```json
{
    "stocks": ["AAPL", "MSFT", "GOOGL", "TSLA", "NVDA"]
}
```

Replace with your actual stock symbols from your TradingView watchlist.

## Step 3: Test It

Run a test to make sure everything works:

```bash
python stock_alert.py --test
```

You should see:
- Stock prices being checked
- A Windows notification if any stock is up >4%
- Log output showing the results

## Step 4: Set Up iPhone Notifications (Optional)

1. Sign up at https://pushover.net
2. Install Pushover app on your iPhone
3. Get your User Key and create an API Token
4. Update `config.json`:

```json
"pushover": {
    "enabled": true,
    "user_key": "your-user-key-here",
    "api_token": "your-api-token-here"
}
```

## Step 5: Run It

Start the script:

```bash
python stock_alert.py
```

Or use the batch file on Windows:

```bash
run_stock_alert.bat
```

The script will now check your stocks at:
- 5:00 PM (17:00)
- 9:30 PM (21:30)
- 10:30 PM (22:30)

## Troubleshooting

**No stocks found?**
- Make sure you added stock symbols to `config.json`
- Stock symbols should be uppercase (e.g., "AAPL" not "aapl")

**No notifications?**
- Check `stock_alert.log` for errors
- Make sure Windows notifications are enabled in Windows settings
- For Pushover, verify your credentials are correct

**Script stops?**
- Check the log file for errors
- Make sure Python stays running (use Task Scheduler for auto-restart)

## Next Steps

- Customize check times in `config.json`
- Adjust the threshold percentage (default: 4%)
- Set up email notifications if desired
- Configure Windows Task Scheduler to run on startup

For more details, see `README.md`.
