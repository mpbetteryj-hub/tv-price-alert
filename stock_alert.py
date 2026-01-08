#!/usr/bin/env python3
"""
TradingView Watchlist Stock Alert System
Monitors stocks for 4%+ price increases and sends alerts at specified times.
"""

import os
import json
import sys
import time
import schedule
import logging
import re
from datetime import datetime
from typing import List, Dict, Optional
import yfinance as yf
from plyer import notification
import requests
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('stock_alert.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class StockMonitor:
    """Monitors stock prices and sends alerts for significant increases."""
    
    def __init__(self, config_file: str = 'config.json'):
        """Initialize the stock monitor with configuration."""
        self.config = self.load_config(config_file)
        self.stocks = []  # Will be populated from watchlist data
        self.watchlist_data = {}  # Store watchlist data: {symbol: {price, change_percent, etc}}
        self.watchlist_urls = []  # Store watchlist URLs
        self.load_stocks()  # Load stocks from watchlist URLs
        
    def load_config(self, config_file: str) -> dict:
        """Load configuration from JSON file."""
        if os.path.exists(config_file):
            with open(config_file, 'r') as f:
                return json.load(f)
        else:
            # Default configuration
            default_config = {
                "watchlist_file": "",  # Path to watchlist text file
                "watchlist_url": [],  # Can be a single URL string or list of URLs
                "stocks": [],
                "threshold_percent": 4.0,
                "check_times": ["17:00", "21:30", "22:30"],
                "notification": {
                    "windows": True,
                    "pushover": {
                        "enabled": False,
                        "user_key": "",
                        "api_token": ""
                    },
                    "email": {
                        "enabled": False,
                        "smtp_server": "",
                        "smtp_port": 587,
                        "email": "",
                        "password": "",
                        "to_email": ""
                    }
                }
            }
            with open(config_file, 'w') as f:
                json.dump(default_config, f, indent=4)
            logger.info(f"Created default config file: {config_file}")
            return default_config
    
    def load_stocks(self) -> List[str]:
        """Load stock symbols from watchlist file or config."""
        stocks = []
        
        # Try to load from watchlist file first
        watchlist_file = self.config.get('watchlist_file', '')
        if watchlist_file and os.path.exists(watchlist_file):
            stocks = self._load_from_watchlist_file(watchlist_file)
            if stocks:
                logger.info(f"Loaded {len(stocks)} symbols from watchlist file: {watchlist_file}")
        
        # Fallback to watchlist URLs if file not found
        if not stocks:
            watchlist_urls = self.config.get('watchlist_url', '')
            watchlist_urls_list = []
            
            if isinstance(watchlist_urls, str) and watchlist_urls:
                watchlist_urls_list = [watchlist_urls]
            elif isinstance(watchlist_urls, list):
                watchlist_urls_list = [url for url in watchlist_urls if url]
            
            if watchlist_urls_list:
                all_watchlist_data = {}
                for url in watchlist_urls_list:
                    fetched_data = self.fetch_tradingview_watchlist_data(url)
                    if fetched_data:
                        all_watchlist_data.update(fetched_data)
                
                if all_watchlist_data:
                    stocks = list(all_watchlist_data.keys())
                    logger.info(f"Loaded {len(stocks)} symbols from watchlist URLs")
        
        # Fallback to manual stocks list
        if not stocks:
            stocks = self.config.get('stocks', [])
            if stocks:
                logger.info(f"Using manual stock list: {len(stocks)} stocks")
        
        if not stocks:
            logger.warning("No stocks configured. Please add watchlist_file, watchlist_url, or stocks to config.json")
        
        self.stocks = stocks
        return self.stocks
    
    def _load_from_watchlist_file(self, file_path: str) -> List[str]:
        """Load symbols from watchlist text file (comma-separated)."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            
            # Split by comma and filter out separators (###)
            symbols = []
            for item in content.split(','):
                symbol = item.strip()
                if symbol and not symbol.startswith('###'):
                    symbols.append(symbol)
            
            return symbols
        except Exception as e:
            logger.error(f"Error reading watchlist file: {e}")
            return []
    
    def fetch_tradingview_watchlist_data(self, url: str) -> Dict[str, Dict]:
        """
        Fetch stock data (symbols, prices, change percentages) from TradingView watchlist URL.
        Returns dict: {symbol: {price, change_percent, ...}}
        """
        logger.info(f"Fetching watchlist data from: {url}")
        watchlist_data = {}
        
        try:
            # Extract watchlist ID from URL
            watchlist_id = self._extract_watchlist_id(url)
            
            if watchlist_id:
                # Try TradingView's API endpoint first
                watchlist_data = self._fetch_from_tradingview_api_with_data(watchlist_id)
            
            # If API method failed, try web scraping
            if not watchlist_data:
                watchlist_data = self._scrape_tradingview_page_with_data(url)
            
            if watchlist_data:
                logger.info(f"Successfully fetched data for {len(watchlist_data)} stocks from watchlist")
            else:
                logger.warning("Could not fetch watchlist data. Please check the URL.")
        
        except Exception as e:
            logger.error(f"Error fetching watchlist data: {e}")
        
        return watchlist_data
    
    def _extract_watchlist_id(self, url: str) -> Optional[str]:
        """Extract watchlist ID from TradingView URL."""
        # Pattern: https://www.tradingview.com/watchlists/123456789/
        match = re.search(r'/watchlists/(\d+)/?', url)
        if match:
            return match.group(1)
        return None
    
    def _fetch_from_tradingview_api_with_data(self, watchlist_id: str) -> Dict[str, Dict]:
        """Try to fetch watchlist data with prices and changes from TradingView's API."""
        try:
            # TradingView's internal API endpoint for watchlist data
            api_url = f"https://symbol-search.tradingview.com/symbol_search/?text=&exchange=&lang=en&search_type=undefined&domain=production&sort_by_country=US"
            
            # Also try the watchlist-specific endpoint
            watchlist_api_url = f"https://www.tradingview.com/api/v1/symbols_list/?watchlist_id={watchlist_id}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'application/json',
                'Referer': 'https://www.tradingview.com/',
            }
            
            response = requests.get(watchlist_api_url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                watchlist_data = {}
                
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            # Extract symbol
                            symbol = item.get('symbol') or item.get('s') or item.get('name') or item.get('f')
                            if symbol:
                                # Clean up symbol
                                clean_symbol = symbol.split(':')[-1].split('.')[0].upper()
                                
                                # Try to extract price and change data if available
                                price = item.get('lp') or item.get('last_price') or item.get('price')
                                change_percent = item.get('chp') or item.get('change_percent') or item.get('change')
                                
                                watchlist_data[clean_symbol] = {
                                    'symbol': clean_symbol,
                                    'price': float(price) if price else None,
                                    'change_percent': float(change_percent) if change_percent else None,
                                    'raw_symbol': symbol
                                }
                
                return watchlist_data
        except Exception as e:
            logger.debug(f"API fetch failed: {e}")
        
        return {}
    
    def _scrape_tradingview_page_with_data(self, url: str) -> Dict[str, Dict]:
        """Scrape stock data (symbols, prices, change percentages) from TradingView watchlist page."""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Referer': 'https://www.tradingview.com/',
            }
            
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            
            html_content = response.text
            watchlist_data = {}
            
            # Method 1: Extract symbols from sharedWatchlist structure (WORKING METHOD from debug)
            soup = BeautifulSoup(html_content, 'html.parser')
            scripts = soup.find_all('script')
            
            for script in scripts:
                if script.string and 'sharedWatchlist' in script.string:
                    content = script.string
                    # Extract symbols array: "symbols":["SYMBOL1","SYMBOL2",...]
                    symbols_match = re.search(r'"symbols"\s*:\s*\[(.*?)\]', content, re.DOTALL)
                    if symbols_match:
                        symbols_str = symbols_match.group(1)
                        # Extract all quoted strings from the array
                        symbols = re.findall(r'"([^"]+)"', symbols_str)
                        
                        # Filter out separators (###) and create watchlist_data entries
                        for symbol in symbols:
                            # Skip separators/headers
                            if symbol.startswith('###'):
                                continue
                            
                            # Store symbol (we'll get prices/changes from TradingView quote API or page)
                            watchlist_data[symbol] = {
                                'symbol': symbol,
                                'price': None,
                                'change_percent': None,
                                'raw_symbol': symbol
                            }
                        
                        logger.info(f"Extracted {len(watchlist_data)} symbols from watchlist structure")
                        
                        # Now try to get prices/changes for these symbols
                        symbols_list = list(watchlist_data.keys())
                        if symbols_list:
                            self._fetch_prices_from_tradingview(watchlist_data, symbols_list)
                        
                        break
            
            # Method 2: Look for symbol links with data attributes
            # Pattern: <a href="/symbols/NASDAQ-AAPL/" data-symbol="AAPL">
            symbol_link_pattern = r'href=["\']/symbols/[^/]+/([^/"]+)["\']'
            symbol_matches = re.findall(symbol_link_pattern, html_content, re.IGNORECASE)
            
            # Method 3: Extract from table rows or list items with price data
            # Look for patterns like: "AAPL" followed by price and change percentage
            price_pattern = r'([A-Z]{1,5})\s*[:\-]?\s*\$?([\d,]+\.?\d*)\s*[\(]?([\+\-]?\d+\.?\d*)%?[\)]?'
            price_matches = re.findall(price_pattern, html_content)
            
            for symbol_match in symbol_matches:
                symbol = symbol_match[0].upper()
                if len(symbol) <= 5 and symbol not in watchlist_data:
                    try:
                        price = float(symbol_match[1].replace(',', ''))
                        change = float(symbol_match[2].replace('%', ''))
                        watchlist_data[symbol] = {
                            'symbol': symbol,
                            'price': price,
                            'change_percent': change
                        }
                    except:
                        pass
            
            # Method 4: Extract from TradingView's data structure in script tags
            # Look for: "s":"AAPL","lp":150.25,"chp":2.5
            data_pattern = r'"s"\s*:\s*"([^"]+)"[^}]*"lp"\s*:\s*([\d.]+)[^}]*"chp"\s*:\s*([\+\-]?\d+\.?\d*)'
            data_matches = re.findall(data_pattern, html_content)
            
            for match in data_matches:
                symbol = match[0].split(':')[-1].split('.')[0].upper()
                if len(symbol) <= 10:  # Allow longer symbols for international stocks
                    try:
                        price = float(match[1])
                        change_percent = float(match[2])
                        watchlist_data[symbol] = {
                            'symbol': symbol,
                            'price': price,
                            'change_percent': change_percent
                        }
                    except:
                        pass
            
            # Method 5: Extract symbols from links (fallback)
            if not watchlist_data:
                links = re.findall(r'/symbols/[^/]+/([^/"]+)', html_content, re.IGNORECASE)
                for link_symbol in links:
                    clean_symbol = link_symbol.split(':')[-1].split('.')[0].upper()
                    if 1 <= len(clean_symbol) <= 10 and clean_symbol not in watchlist_data:
                        watchlist_data[clean_symbol] = {
                            'symbol': clean_symbol,
                            'price': None,
                            'change_percent': None
                        }
            
            return watchlist_data
        
        except Exception as e:
            logger.error(f"Error scraping TradingView page: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return {}
    
    def _extract_data_from_json(self, data: dict) -> Dict[str, Dict]:
        """Extract stock data from JSON structure."""
        watchlist_data = {}
        
        def traverse(obj, path=""):
            if isinstance(obj, dict):
                # Look for symbol and price data
                symbol = obj.get('s') or obj.get('symbol') or obj.get('name') or obj.get('f')
                if symbol:
                    clean_symbol = str(symbol).split(':')[-1].split('.')[0].upper()
                    if 1 <= len(clean_symbol) <= 10:
                        price = obj.get('lp') or obj.get('last_price') or obj.get('price') or obj.get('c')
                        change_percent = obj.get('chp') or obj.get('change_percent') or obj.get('change') or obj.get('p')
                        
                        watchlist_data[clean_symbol] = {
                            'symbol': clean_symbol,
                            'price': float(price) if price else None,
                            'change_percent': float(change_percent) if change_percent else None
                        }
                
                # Recursively traverse
                for key, value in obj.items():
                    traverse(value, f"{path}.{key}")
            elif isinstance(obj, list):
                for item in obj:
                    traverse(item, path)
        
        traverse(data)
        return watchlist_data
    
    def _fetch_prices_from_tradingview(self, watchlist_data: Dict[str, Dict], symbols_list: List[str]):
        """Fetch prices and change percentages using yfinance for standard stock symbols."""
        try:
            logger.info(f"Fetching prices for {len(symbols_list)} symbols...")
            prices_fetched = 0
            
            for symbol in symbols_list:
                # Try to extract base symbol for yfinance
                # Format: NASDAQ:AAPL -> AAPL, NYSE:MSFT -> MSFT
                base_symbol = None
                
                if ':' in symbol:
                    # Extract base symbol (e.g., NASDAQ:AAPL -> AAPL)
                    base_symbol = symbol.split(':')[-1].split('.')[0]
                    # Remove exchange prefixes like NASDAQ, NYSE, etc.
                    if base_symbol and len(base_symbol) <= 10:
                        # Try yfinance for standard stock symbols
                        try:
                            ticker = yf.Ticker(base_symbol)
                            info = ticker.history(period="2d")
                            if not info.empty:
                                current_close = info['Close'].iloc[-1]
                                previous_close = info['Close'].iloc[-2] if len(info) > 1 else current_close
                                percent_change = ((current_close - previous_close) / previous_close) * 100
                                
                                watchlist_data[symbol]['price'] = float(current_close)
                                watchlist_data[symbol]['change_percent'] = float(percent_change)
                                prices_fetched += 1
                        except Exception as e:
                            logger.debug(f"Could not fetch price for {symbol} ({base_symbol}): {e}")
                            pass
            
            logger.info(f"Successfully fetched prices for {prices_fetched} out of {len(symbols_list)} symbols")
        
        except Exception as e:
            logger.error(f"Error fetching prices: {e}")
    
    def _extract_base_symbol(self, tradingview_symbol: str) -> Optional[str]:
        """Extract base symbol from TradingView format (e.g., NASDAQ:AAPL -> AAPL)."""
        if ':' in tradingview_symbol:
            # Format: EXCHANGE:SYMBOL or EXCHANGE:SYMBOL.SUFFIX
            base = tradingview_symbol.split(':')[-1].split('.')[0]
            # Remove any special characters like !, etc.
            base = base.replace('!', '').strip()
            return base.upper() if base else None
        return tradingview_symbol.upper()
    
    def get_stock_price_and_change(self, tradingview_symbol: str) -> Optional[Dict]:
        """Fetch current stock price and percentage change using yfinance."""
        try:
            # Extract base symbol for yfinance
            base_symbol = self._extract_base_symbol(tradingview_symbol)
            if not base_symbol:
                return None
            
            # Get ticker and price data
            ticker = yf.Ticker(base_symbol)
            info = ticker.history(period="2d")
            
            if info.empty:
                logger.debug(f"No data found for {tradingview_symbol} (base: {base_symbol})")
                return None
            
            # Get current and previous day's closing prices
            current_close = info['Close'].iloc[-1]
            previous_close = info['Close'].iloc[-2] if len(info) > 1 else current_close
            
            # Calculate percentage change
            percent_change = ((current_close - previous_close) / previous_close) * 100
            
            return {
                'symbol': tradingview_symbol,
                'base_symbol': base_symbol,
                'current_price': float(current_close),
                'previous_price': float(previous_close),
                'percent_change': float(percent_change),
                'change': float(current_close - previous_close)
            }
        except Exception as e:
            logger.debug(f"Error fetching data for {tradingview_symbol}: {e}")
            return None
    
    def get_stock_price(self, symbol: str) -> Optional[Dict]:
        """Legacy method - redirects to get_stock_price_and_change."""
        return self.get_stock_price_and_change(symbol)
    
    def check_stocks(self):
        """Check all stocks for price increases above threshold using yfinance."""
        logger.info("Starting stock check...")
        threshold = self.config.get('threshold_percent', 4.0)
        alert_stocks = []
        
        logger.info(f"Checking {len(self.stocks)} stocks for {threshold}%+ increases...")
        
        # Check each stock using yfinance
        for tradingview_symbol in self.stocks:
            stock_data = self.get_stock_price_and_change(tradingview_symbol)
            
            if stock_data and stock_data['percent_change'] > threshold:
                alert_stocks.append(stock_data)
                logger.info(
                    f"ALERT: {tradingview_symbol} ({stock_data['base_symbol']}) "
                    f"increased by {stock_data['percent_change']:.2f}% "
                    f"(${stock_data['current_price']:.2f})"
                )
        
        if alert_stocks:
            self.send_alerts(alert_stocks)
            logger.info(f"Found {len(alert_stocks)} stocks exceeding {threshold}% threshold")
        else:
            logger.info(f"No stocks exceeded the {threshold}% threshold.")
    
    def send_alerts(self, stocks: List[Dict]):
        """Send notifications for stocks that exceeded threshold."""
        message = self.format_alert_message(stocks)
        
        # Windows notification
        if self.config.get('notification', {}).get('windows', True):
            self.send_windows_notification(stocks, message)
        
        # Pushover notification (for iPhone)
        pushover_config = self.config.get('notification', {}).get('pushover', {})
        if pushover_config.get('enabled', False):
            self.send_pushover_notification(stocks, message)
        
        # Email notification
        email_config = self.config.get('notification', {}).get('email', {})
        if email_config.get('enabled', False):
            self.send_email_notification(stocks, message)
    
    def format_alert_message(self, stocks: List[Dict]) -> str:
        """Format alert message for notifications."""
        lines = [f"🚨 {len(stocks)} stock(s) increased >4%:"]
        for stock in stocks:
            lines.append(
                f"{stock['symbol']}: +{stock['percent_change']:.2f}% "
                f"(${stock['current_price']:.2f})"
            )
        return "\n".join(lines)
    
    def send_windows_notification(self, stocks: List[Dict], message: str):
        """Send Windows desktop notification."""
        try:
            title = f"Stock Alert: {len(stocks)} Stock(s) Up >4%"
            notification.notify(
                title=title,
                message=message,
                app_name="Stock Alert",
                timeout=10
            )
            logger.info("Windows notification sent")
        except Exception as e:
            logger.error(f"Error sending Windows notification: {e}")
    
    def send_pushover_notification(self, stocks: List[Dict], message: str):
        """Send Pushover notification (works on iPhone)."""
        try:
            pushover_config = self.config['notification']['pushover']
            user_key = pushover_config.get('user_key')
            api_token = pushover_config.get('api_token')
            
            if not user_key or not api_token:
                logger.error("Pushover credentials not configured")
                return
            
            title = f"Stock Alert: {len(stocks)} Stock(s) Up >4%"
            
            response = requests.post(
                "https://api.pushover.net/1/messages.json",
                data={
                    "token": api_token,
                    "user": user_key,
                    "title": title,
                    "message": message,
                    "priority": 1
                }
            )
            
            if response.status_code == 200:
                logger.info("Pushover notification sent")
            else:
                logger.error(f"Pushover API error: {response.text}")
        except Exception as e:
            logger.error(f"Error sending Pushover notification: {e}")
    
    def send_email_notification(self, stocks: List[Dict], message: str):
        """Send email notification."""
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            email_config = self.config['notification']['email']
            smtp_server = email_config.get('smtp_server')
            smtp_port = email_config.get('smtp_port', 587)
            email = email_config.get('email')
            password = email_config.get('password')
            to_email = email_config.get('to_email')
            
            if not all([smtp_server, email, password, to_email]):
                logger.error("Email configuration incomplete")
                return
            
            msg = MIMEMultipart()
            msg['From'] = email
            msg['To'] = to_email
            msg['Subject'] = f"Stock Alert: {len(stocks)} Stock(s) Up >4%"
            msg.attach(MIMEText(message, 'plain'))
            
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(email, password)
            server.send_message(msg)
            server.quit()
            
            logger.info("Email notification sent")
        except Exception as e:
            logger.error(f"Error sending email notification: {e}")
    
    def run_scheduler(self):
        """Start the scheduler to run checks at specified times."""
        check_times = self.config.get('check_times', ['17:00', '21:30', '22:30'])
        
        for time_str in check_times:
            schedule.every().day.at(time_str).do(self.check_stocks)
            logger.info(f"Scheduled check at {time_str}")
        
        logger.info("Scheduler started. Waiting for scheduled times...")
        logger.info(f"Next checks at: {', '.join(check_times)}")
        
        # Run continuously
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute


def main():
    """Main entry point."""
    # Check for test mode
    test_mode = '--test' in sys.argv or '-t' in sys.argv
    
    logger.info("Starting Stock Alert System...")
    
    monitor = StockMonitor()
    
    if not monitor.stocks:
        logger.error("No stocks configured. Please add stocks to config.json")
        return
    
    logger.info(f"Monitoring {len(monitor.stocks)} stocks: {', '.join(monitor.stocks)}")
    
    if test_mode:
        logger.info("TEST MODE: Running check immediately...")
        monitor.check_stocks()
        logger.info("Test complete. Exiting.")
        return
    
    # Run scheduler
    try:
        monitor.run_scheduler()
    except KeyboardInterrupt:
        logger.info("Shutting down...")


if __name__ == "__main__":
    main()
