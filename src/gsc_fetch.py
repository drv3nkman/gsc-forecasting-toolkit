# Copyright (c) 2024 Dan MacKinnon
# Licensed under the MIT License - see LICENSE file for details

"""
Google Search Console Direct Fetcher

This script fetches historical search performance data from Google Search Console API
using direct OAuth2 authentication. It supports interactive authentication flow and
local token storage for subsequent runs.

Features:
- Direct OAuth2 authentication with GSC
- Local token storage and management
- Configurable property URL via command line
- Custom date range support
- Efficient data fetching with pagination
- CSV output with standard schema
"""

from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
import os
import json
import csv
import argparse
from urllib.parse import urlparse
import logging
from pathlib import Path

# Google API imports
from google_auth_oauthlib.flow import InstalledAppFlow, Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Utility imports
from dotenv import load_dotenv
import backoff

# Set up paths
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_DIR = BASE_DIR / 'config'
ENV_FILE = CONFIG_DIR / '.env'
TOKEN_FILE = CONFIG_DIR / 'gsc_tokens.json'
SECRETS_FILE = CONFIG_DIR / 'direct_client_secrets.json'

# Load environment variables from config directory
load_dotenv(ENV_FILE)

# Type aliases
SearchAnalyticsRow = Dict[str, Any]

# Constants
SCOPES = ['https://www.googleapis.com/auth/webmasters.readonly']
MAX_RETRIES = 10
MAX_DAILY_REQUESTS = 2000

class GSCDirectFetcher:
    """Handles direct OAuth2 authentication and data fetching from Google Search Console."""
    
    def __init__(self, property_url: str, debug: bool = False):
        """Initialize the GSC Direct Fetcher.
        
        Args:
            property_url: The website URL to fetch data for
            debug: Enable debug logging
        """
        self.property_url = property_url
        self.debug = debug
        self.credentials = None
        self.service = None
        self.daily_request_count = 0
        self.setup_logging()
        
    def setup_logging(self):
        """Configure logging with appropriate level and format."""
        level = logging.DEBUG if self.debug else logging.INFO
        logging.basicConfig(
            level=level,
            format='%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    
    def authenticate(self) -> bool:
        """Handle direct OAuth2 authentication with Google.
        
        Returns:
            bool: True if authentication successful, False otherwise
        """
        try:
            if not SECRETS_FILE.exists():
                logging.error(f"Client secrets file not found: {SECRETS_FILE}")
                return False

            # Start new OAuth flow
            flow = InstalledAppFlow.from_client_secrets_file(
                str(SECRETS_FILE),
                SCOPES
            )
            
            # Run the local server flow
            creds = flow.run_local_server(port=8085)
            
            self.credentials = creds
            self.service = build('searchconsole', 'v1', credentials=creds)
            return True
            
        except Exception as e:
            logging.error(f"Authentication failed: {e}")
            return False
    
    def verify_property_access(self) -> bool:
        """Verify access to the specified property.
        
        Returns:
            bool: True if property is accessible, False otherwise
        """
        try:
            sites = self.service.sites().list().execute()
            accessible_sites = [site['siteUrl'] for site in sites.get('siteEntry', [])]
            
            if self.debug:
                logging.debug("Accessible properties:")
                for site in accessible_sites:
                    logging.debug(f"- {site}")
            
            return self.property_url in accessible_sites
            
        except Exception as e:
            logging.error(f"Error verifying property access: {e}")
            return False
    
    def check_daily_quota(self) -> bool:
        """Check if daily API quota is exceeded.
        
        Returns:
            bool: True if quota available, False if exceeded
        """
        if self.daily_request_count >= MAX_DAILY_REQUESTS:
            logging.warning("Daily quota reached. Please run the script again tomorrow.")
            return False
        return True
    
    @backoff.on_exception(
        backoff.expo,
        HttpError,
        max_tries=MAX_RETRIES,
        giveup=lambda e: e.resp.status not in [429, 500, 503]
    )
    def make_request(
        self,
        start_date: str,
        end_date: str,
        start_row: int = 0
    ) -> Dict[str, Any]:
        """Make a request to the Search Console API with exponential backoff.
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            start_row: Starting row for pagination
            
        Returns:
            Dict containing the API response
            
        Raises:
            HttpError: If the request fails after max retries
        """
        if not self.check_daily_quota():
            raise Exception("Daily quota exceeded")
        
        self.daily_request_count += 1
        
        body = {
            'startDate': start_date,
            'endDate': end_date,
            'dimensions': ['date', 'query', 'page'],
            'rowLimit': 25000,
            'startRow': start_row,
            'searchType': 'web'
        }
        
        return self.service.searchanalytics().query(
            siteUrl=self.property_url, 
            body=body
        ).execute()
    
    def fetch_data(
        self,
        start_date: str,
        end_date: str,
        start_row: int = 0
    ) -> Tuple[List[SearchAnalyticsRow], int, int, int]:
        """Fetch search analytics data for a given date range.
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            start_row: Starting row for pagination
            
        Returns:
            Tuple containing:
            - List of search analytics rows
            - Total clicks
            - Total impressions
            - Next start row
        """
        all_rows = []
        total_clicks = 0
        total_impressions = 0
        
        try:
            response = self.make_request(start_date, end_date, start_row)
            
            if 'rows' not in response:
                logging.info("No data found for the specified date range")
                return all_rows, total_clicks, total_impressions, start_row
            
            rows = response['rows']
            all_rows.extend(rows)
            
            for row in rows:
                total_clicks += row['clicks']
                total_impressions += row['impressions']
            
            logging.info(f"Fetched {len(rows)} rows")
            
            if len(rows) == 25000:  # Max rows per request
                start_row += len(rows)
            
        except HttpError as error:
            logging.error(f"API request failed: {error}")
            if error.resp.status in [429, 500, 503]:
                logging.info("This error will trigger a retry with backoff")
            raise
        
        return all_rows, total_clicks, total_impressions, start_row
    
    def save_to_csv(
        self,
        data: List[SearchAnalyticsRow],
        start_date: str,
        end_date: str
    ) -> str:
        """Save fetched data to a CSV file.
        
        Args:
            data: List of search analytics rows
            start_date: Start date of the data
            end_date: End date of the data
            
        Returns:
            str: Path to the saved CSV file
        """
        domain = urlparse(self.property_url).netloc
        
        # Create data directory structure if it doesn't exist
        data_dir = BASE_DIR / 'data' / domain
        data_dir.mkdir(parents=True, exist_ok=True)
        
        # Create filename with domain and date range
        filename = data_dir / f'search_console_data_{domain}_{start_date}_to_{end_date}.csv'
        file_exists = filename.exists()
        
        with open(filename, 'a', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            if not file_exists:
                writer.writerow(['Date', 'Query', 'Page', 'Clicks', 'Impressions', 'CTR', 'Position'])
            
            for row in data:
                writer.writerow([
                    row['keys'][0],  # Date
                    row['keys'][1],  # Query
                    row['keys'][2],  # Page
                    row['clicks'],
                    row['impressions'],
                    f"{row['ctr']:.2%}",
                    f"{row['position']:.2f}"
                ])
        
        logging.info(f"Data saved to {filename}")
        return str(filename)

def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(description='Google Search Console Direct Fetcher')
    parser.add_argument(
        '--property-url',
        type=str,
        required=True,
        help='The GSC property URL to fetch data for (e.g., https://www.example.com/)'
    )
    parser.add_argument(
        '--custom-start-date',
        type=str,
        help='Custom start date in YYYY-MM-DD format'
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug mode with verbose logging'
    )
    args = parser.parse_args()
    
    # Initialize fetcher
    fetcher = GSCDirectFetcher(args.property_url, debug=args.debug)
    
    # Authenticate
    if not fetcher.authenticate():
        logging.error("Authentication failed")
        return
    
    # Verify property access
    if not fetcher.verify_property_access():
        logging.error(f"No access to property: {args.property_url}")
        return
    
    # Calculate date range
    end_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    if args.custom_start_date:
        start_date = args.custom_start_date
    else:
        start_date = (datetime.now() - timedelta(days=16*30)).strftime('%Y-%m-%d')
    
    logging.info(f"Fetching data from {start_date} to {end_date}")
    
    try:
        # Fetch and save data
        data, clicks, impressions, _ = fetcher.fetch_data(start_date, end_date)
        if data:
            filename = fetcher.save_to_csv(data, start_date, end_date)
            logging.info(f"Successfully saved {len(data)} rows")
            logging.info(f"Total clicks: {clicks}")
            logging.info(f"Total impressions: {impressions}")
        else:
            logging.warning("No data found for the specified date range")
            
    except Exception as e:
        logging.error(f"Error fetching data: {e}")
        return

if __name__ == "__main__":
    main() 