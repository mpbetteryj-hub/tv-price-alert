#!/usr/bin/env python3
"""
Debug script to inspect TradingView watchlist HTML and find the data structure.
"""

import requests
from bs4 import BeautifulSoup
import re
import json

def debug_watchlist(url):
    """Fetch and analyze TradingView watchlist page."""
    print(f"Fetching: {url}\n")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://www.tradingview.com/',
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        html = response.text
        print(f"Page loaded successfully ({len(html)} characters)\n")
        
        # Save HTML to file for inspection
        try:
            with open('watchlist_debug.html', 'w', encoding='utf-8') as f:
                f.write(html)
            print("Saved HTML to: watchlist_debug.html\n")
        except Exception as e:
            print(f"Could not save HTML file: {e}\n")
        
        # Look for script tags with data
        soup = BeautifulSoup(html, 'html.parser')
        scripts = soup.find_all('script')
        
        print("=" * 80)
        print("EXTRACTING WATCHLIST DATA:")
        print("=" * 80)
        
        # Look for the sharedWatchlist structure we saw
        for i, script in enumerate(scripts):
            if script.string and 'sharedWatchlist' in script.string:
                content = script.string
                print(f"\nFound sharedWatchlist in Script Tag #{i}")
                print(f"Content length: {len(content)} characters")
                
                # Extract symbols array directly - it's in the format: "symbols":["SYMBOL1","SYMBOL2",...]
                symbols_match = re.search(r'"symbols"\s*:\s*\[(.*?)\]', content, re.DOTALL)
                if symbols_match:
                    symbols_str = symbols_match.group(1)
                    # Extract all quoted strings from the array
                    symbols = re.findall(r'"([^"]+)"', symbols_str)
                    print(f"\n[SUCCESS] Extracted {len(symbols)} symbols from watchlist:")
                    for symbol in symbols[:30]:  # Show first 30
                        print(f"  - {symbol}")
                    if len(symbols) > 30:
                        print(f"  ... and {len(symbols) - 30} more")
                    
                    # Also try to extract watchlist name and ID
                    name_match = re.search(r'"name"\s*:\s*"([^"]+)"', content)
                    id_match = re.search(r'"id"\s*:\s*(\d+)', content)
                    if name_match:
                        print(f"\nWatchlist Name: {name_match.group(1)}")
                    if id_match:
                        print(f"Watchlist ID: {id_match.group(1)}")
                    
                    print(f"\n[SUCCESS] Successfully extracted {len(symbols)} symbols!")
                    return symbols
                else:
                    print("Could not find symbols array in expected format")
                    # Show a sample of the content to debug
                    print(f"\nSample content around 'symbols':")
                    idx = content.find('symbols')
                    if idx >= 0:
                        sample = content[max(0, idx-50):min(len(content), idx+500)]
                        print(sample)
        
        # Look for data attributes
        print("\n" + "=" * 80)
        print("LOOKING FOR DATA ATTRIBUTES:")
        print("=" * 80)
        
        elements_with_data = soup.find_all(attrs={"data-symbol": True})
        if elements_with_data:
            print(f"Found {len(elements_with_data)} elements with data-symbol")
            for elem in elements_with_data[:5]:
                print(f"  - {elem.get('data-symbol')}")
        
        # Look for links to symbols
        print("\n" + "=" * 80)
        print("LOOKING FOR SYMBOL LINKS:")
        print("=" * 80)
        
        symbol_links = soup.find_all('a', href=re.compile(r'/symbols/'))
        if symbol_links:
            print(f"Found {len(symbol_links)} symbol links")
            for link in symbol_links[:10]:
                href = link.get('href', '')
                text = link.get_text(strip=True)
                print(f"  - {href} | Text: {text}")
        
        # Look for table rows or list items
        print("\n" + "=" * 80)
        print("LOOKING FOR TABLE/LIST STRUCTURES:")
        print("=" * 80)
        
        tables = soup.find_all('table')
        if tables:
            print(f"Found {len(tables)} tables")
        
        lists = soup.find_all(['ul', 'ol'])
        if lists:
            print(f"Found {len(lists)} lists")
        
        # Try to find the watchlist ID from URL
        watchlist_id_match = re.search(r'/watchlists/(\d+)/?', url)
        if watchlist_id_match:
            watchlist_id = watchlist_id_match.group(1)
            print(f"\nWatchlist ID from URL: {watchlist_id}")
            
            # Try the API endpoint
            print("\n" + "=" * 80)
            print("TESTING API ENDPOINT:")
            print("=" * 80)
            
            api_url = f"https://www.tradingview.com/api/v1/symbols_list/?watchlist_id={watchlist_id}"
            print(f"Trying: {api_url}")
            
            api_response = requests.get(api_url, headers=headers, timeout=10)
            print(f"Status: {api_response.status_code}")
            
            if api_response.status_code == 200:
                try:
                    api_data = api_response.json()
                    print(f"API Response type: {type(api_data)}")
                    if isinstance(api_data, list):
                        print(f"Found {len(api_data)} items")
                        if api_data:
                            print(f"First item: {api_data[0]}")
                    elif isinstance(api_data, dict):
                        print(f"Keys: {list(api_data.keys())}")
                        print(f"Sample: {str(api_data)[:500]}")
                except:
                    print(f"Response text (first 500 chars): {api_response.text[:500]}")
            else:
                print(f"Error: {api_response.text[:500]}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Test with one watchlist URL
    test_url = "https://www.tradingview.com/watchlists/198230688/"
    print("=" * 80)
    print("TRADINGVIEW WATCHLIST DEBUGGER")
    print("=" * 80)
    debug_watchlist(test_url)
