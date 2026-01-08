#!/usr/bin/env python3
"""
Helper script to extract stock symbols from various sources.
This can help populate your config.json with stock symbols.
"""

import json
import re
from typing import List


def extract_from_text(text: str) -> List[str]:
    """
    Extract stock symbols from text.
    Looks for uppercase 1-5 letter symbols (common stock ticker format).
    """
    # Pattern for stock symbols: 1-5 uppercase letters, possibly followed by exchange suffix
    pattern = r'\b([A-Z]{1,5})(?:\.[A-Z]+)?\b'
    matches = re.findall(pattern, text)
    
    # Filter out common false positives
    common_words = {'THE', 'AND', 'FOR', 'ARE', 'BUT', 'NOT', 'YOU', 'ALL', 'CAN', 'HER', 'WAS', 'ONE', 'OUR', 'OUT', 'DAY', 'GET', 'HAS', 'HIM', 'HIS', 'HOW', 'ITS', 'MAY', 'NEW', 'NOW', 'OLD', 'SEE', 'TWO', 'WHO', 'WAY', 'USE', 'MAN', 'MEN', 'YEAR', 'YEARS'}
    
    symbols = [m for m in matches if m not in common_words and len(m) >= 1]
    return sorted(list(set(symbols)))


def extract_from_csv(csv_file: str) -> List[str]:
    """Extract stock symbols from a CSV file."""
    symbols = []
    try:
        with open(csv_file, 'r') as f:
            for line in f:
                # Try to find symbols in each line
                line_symbols = extract_from_text(line)
                symbols.extend(line_symbols)
    except Exception as e:
        print(f"Error reading CSV file: {e}")
    
    return sorted(list(set(symbols)))


def update_config(stocks: List[str], config_file: str = 'config.json'):
    """Update config.json with extracted stock symbols."""
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        # Merge with existing stocks, avoiding duplicates
        existing_stocks = set(config.get('stocks', []))
        new_stocks = set(stocks)
        all_stocks = sorted(list(existing_stocks | new_stocks))
        
        config['stocks'] = all_stocks
        
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=4)
        
        print(f"Updated config.json with {len(all_stocks)} stocks:")
        print(', '.join(all_stocks))
    except Exception as e:
        print(f"Error updating config: {e}")


def main():
    """Main function for interactive stock extraction."""
    print("Stock Symbol Extractor")
    print("=" * 50)
    print("\nOptions:")
    print("1. Extract from text (paste watchlist content)")
    print("2. Extract from CSV file")
    print("3. Manual entry")
    
    choice = input("\nEnter choice (1-3): ").strip()
    
    stocks = []
    
    if choice == '1':
        print("\nPaste your watchlist content (press Enter twice when done):")
        lines = []
        while True:
            line = input()
            if line == '':
                break
            lines.append(line)
        text = '\n'.join(lines)
        stocks = extract_from_text(text)
    
    elif choice == '2':
        csv_file = input("Enter CSV file path: ").strip()
        stocks = extract_from_csv(csv_file)
    
    elif choice == '3':
        print("\nEnter stock symbols (comma-separated):")
        symbols_input = input().strip()
        stocks = [s.strip().upper() for s in symbols_input.split(',') if s.strip()]
    
    else:
        print("Invalid choice")
        return
    
    if stocks:
        print(f"\nExtracted {len(stocks)} stock symbols:")
        print(', '.join(stocks))
        
        update = input("\nUpdate config.json? (y/n): ").strip().lower()
        if update == 'y':
            update_config(stocks)
    else:
        print("No stock symbols found")


if __name__ == "__main__":
    main()
