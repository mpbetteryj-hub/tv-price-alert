# Simple Setup Guide - Step by Step

Follow these steps in order:

## Step 1: Install Python Packages
Open PowerShell or Command Prompt in this folder and run:
```
pip install -r requirements.txt
```

## Step 2: Add Your TradingView Watchlist URL (EASIEST WAY!)

Open `config.json` and paste your TradingView watchlist URL:

**Find this line:**
```json
"watchlist_url": "",
```

**Replace with your TradingView watchlist URL:**
```json
"watchlist_url": "https://www.tradingview.com/watchlists/123456789/",
```

**How to get your watchlist URL:**
1. Go to TradingView.com
2. Open your watchlist
3. Copy the URL from your browser's address bar
4. Paste it into `config.json`

**OR** if you prefer to manually add stocks, leave `watchlist_url` empty and add stocks to the `"stocks"` array instead.

Save the file.

## Step 3: Install Additional Packages (if needed)
If you're using a watchlist URL, run:
```
pip install beautifulsoup4 lxml
```

Or just reinstall all requirements:
```
pip install -r requirements.txt
```

## Step 4: Test It Works
Run this command to test immediately:
```
python stock_alert.py --test
```

You should see:
- The script fetching stocks from your watchlist URL (if you used one)
- A check of your stocks
- A Windows notification if any stock is up >4%
- Output in the terminal showing which stocks were found

## Step 5: Set Up iPhone Notifications (Optional - Skip if you only want Windows alerts)

### 5a. Create Pushover Account
1. Go to https://pushover.net
2. Sign up (free)
3. Install Pushover app on your iPhone

### 5b. Get Your Keys
1. Log into Pushover website
2. Copy your "User Key" (shown on main page)
3. Click "Create an Application"
4. Name it "Stock Alerts" and create it
5. Copy the "API Token/Key"

### 5c. Update config.json
Open `config.json` and find the `pushover` section. Update it:

```json
"pushover": {
    "enabled": true,
    "user_key": "paste-your-user-key-here",
    "api_token": "paste-your-api-token-here"
}
```

Save the file.

## Step 6: Run the Script
Double-click `run_stock_alert.bat` OR run:
```
python stock_alert.py
```

**The script will now:**
- Check your stocks at 5:00 PM, 9:30 PM, and 10:30 PM every day
- Send you notifications when stocks go up >4%
- Keep running until you close it

## Step 7: Keep It Running (Optional)
To keep it running all the time, set up Windows Task Scheduler:
1. Open Task Scheduler
2. Create Basic Task
3. Name it "Stock Alerts"
4. Trigger: "When I log on"
5. Action: "Start a program"
6. Program: `pythonw.exe`
7. Arguments: `stock_alert.py`
8. Start in: `C:\Users\Administrator\Projects\Cursor\tv price alert`

---

## That's It!

**Summary:**
1. ✅ Install packages: `pip install -r requirements.txt`
2. ✅ Edit `config.json` - paste your TradingView watchlist URL (or add stocks manually)
3. ✅ Test: `python stock_alert.py --test`
4. ✅ (Optional) Set up Pushover for iPhone
5. ✅ Run: `python stock_alert.py`

**Note:** If you use a watchlist URL, the script will automatically fetch stocks from it every time it runs, so you don't need to manually update the stock list!

**Need help?** Check `stock_alert.log` for errors.
