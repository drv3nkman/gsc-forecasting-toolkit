# Copyright (c) 2024 Dan MacKinnon
# Licensed under the MIT License - see LICENSE file for details

"""
Google Search Console Data Combiner

This script combines multiple CSV files from Google Search Console into a single file,
with efficient memory usage, parallel processing, and robust error handling.
"""

import os
import pandas as pd
import glob
import psutil
import logging
from datetime import datetime
from typing import Tuple, List, Optional, Set
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from tqdm import tqdm


@dataclass
class Config:
    """Configuration for the SearchConsoleDataCombiner."""
    directory: str
    domain: str
    chunk_size: int = 10000
    max_memory_percent: float = 25.0
    expected_columns: List[str] = None
    
    def __post_init__(self):
        if self.expected_columns is None:
            self.expected_columns = ['Date', 'Query', 'Page', 'Clicks', 'Impressions', 'CTR', 'Position']


class SearchConsoleDataCombiner:
    def __init__(self, config: Config):
        """Initialize the combiner with configuration."""
        self.config = config
        self.directory = config.directory
        self.domain = config.domain
        self.pattern = f'search_console_data_{config.domain}_*.csv'
        self.output_file = os.path.join(config.directory, f'{config.domain}_combined_search_console_data.csv')
        self.temp_output = os.path.join(config.directory, f'{config.domain}_temp_combined.csv')
        self.processed_dates = set()
        self.process = psutil.Process()
        self.chunk_size = self.calculate_optimal_chunk_size()
        self.setup_logging()

    def setup_logging(self):
        """Set up detailed logging configuration."""
        log_file = os.path.join(
            self.directory, 
            f'combine_{self.domain}_{datetime.now():%Y%m%d_%H%M%S}.log'
        )
        file_handler = logging.FileHandler(log_file)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(file_handler)
        
        # Log initial state
        logging.info(f"Initializing SearchConsoleDataCombiner for domain: {self.domain}")
        logging.info(f"Initial memory usage: {self.process.memory_info().rss / 1024 / 1024:.2f} MB")
        logging.info(f"Optimal chunk size: {self.chunk_size:,} rows")

    def calculate_optimal_chunk_size(self) -> int:
        """Calculate optimal chunk size based on available memory."""
        available_memory = psutil.virtual_memory().available
        optimal_size = int((available_memory * self.config.max_memory_percent / 100) / 
                         (8 * len(self.config.expected_columns)))
        return min(self.config.chunk_size, optimal_size)

    def extract_date_range(self, filename: str) -> Tuple[Optional[datetime], Optional[datetime]]:
        """Extract start and end dates from filename."""
        import re
        match = re.search(r'(\d{4}-\d{2}-\d{2})_to_(\d{4}-\d{2}-\d{2})', filename)
        if match:
            return (
                datetime.strptime(match.group(1), '%Y-%m-%d'),
                datetime.strptime(match.group(2), '%Y-%m-%d')
            )
        return None, None

    def get_files_with_dates(self) -> List[Tuple[str, datetime, datetime]]:
        """Get all matching files with their date ranges."""
        all_files = glob.glob(os.path.join(self.directory, self.pattern))
        files_with_dates = []
        
        for file in all_files:
            start_date, end_date = self.extract_date_range(file)
            if start_date and end_date:
                files_with_dates.append((file, start_date, end_date))
        
        return sorted(files_with_dates, key=lambda x: x[1])

    def ensure_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ensure dataframe has all expected columns."""
        for col in self.config.expected_columns:
            if col not in df.columns:
                if col in ['CTR', 'Position']:
                    df[col] = 0.0
                elif col in ['Clicks', 'Impressions']:
                    df[col] = 0
                else:
                    df[col] = ''
        return df[self.config.expected_columns]

    def validate_chunk(self, chunk: pd.DataFrame) -> pd.DataFrame:
        """Validate and clean data in chunk."""
        # Remove rows with invalid dates
        chunk = chunk[pd.to_datetime(chunk['Date'], errors='coerce').notna()]
        
        # Ensure numeric columns are numeric
        for col in ['Clicks', 'Impressions']:
            chunk[col] = pd.to_numeric(chunk[col], errors='coerce').fillna(0).astype(int)
        
        # Ensure CTR and Position are within valid ranges
        chunk['CTR'] = pd.to_numeric(chunk['CTR'], errors='coerce').fillna(0).clip(0, 1)
        chunk['Position'] = pd.to_numeric(chunk['Position'], errors='coerce').fillna(100).clip(1, 100)
        
        # Log validation results
        invalid_count = len(chunk[chunk.isna().any(axis=1)])
        if invalid_count > 0:
            logging.warning(f"Found {invalid_count} rows with invalid data")
        
        return chunk

    def process_chunk_stats(self, chunk: pd.DataFrame) -> tuple:
        """Process statistics for a single chunk."""
        return (
            len(chunk),
            chunk['Date'].tolist(),
            set(chunk['Query']),
            set(chunk['Page'])
        )

    def print_statistics(self):
        """Print statistics using parallel processing."""
        if not os.path.exists(self.output_file):
            logging.warning("No output file found for statistics")
            return

        logging.info("Calculating final statistics...")
        chunks = pd.read_csv(self.output_file, chunksize=self.chunk_size)
        
        with ThreadPoolExecutor() as executor:
            results = list(tqdm(
                executor.map(self.process_chunk_stats, chunks),
                desc="Processing statistics"
            ))
        
        total_rows = sum(r[0] for r in results)
        dates = [d for r in results for d in r[1]]
        queries = set().union(*[r[2] for r in results])
        pages = set().union(*[r[3] for r in results])
        
        memory_usage = self.process.memory_info().rss / 1024 / 1024
        
        logging.info("Final Statistics:")
        logging.info(f"Total rows: {total_rows:,}")
        logging.info(f"Date range: {min(dates)} to {max(dates)}")
        logging.info(f"Total unique queries: {len(queries):,}")
        logging.info(f"Total unique pages: {len(pages):,}")
        logging.info(f"Final memory usage: {memory_usage:.2f} MB")

    def merge_file(self, file_path: str, start_date: datetime, end_date: datetime):
        """Merge file with error recovery."""
        temp_backup = f"{self.output_file}.bak"
        
        try:
            logging.info(f"Processing: {os.path.basename(file_path)}")
            
            # First, read and process the new file
            chunks = []
            total_rows = 0
            
            # Count total rows for progress bar
            with open(file_path, 'r') as f:
                total_rows = sum(1 for _ in f) - 1  # subtract header
            
            logging.info(f"Processing {total_rows:,} rows from new file")
            
            # Process new file in chunks with progress bar
            reader = pd.read_csv(file_path, chunksize=self.chunk_size)
            processed_df = pd.DataFrame()
            
            for chunk in tqdm(reader, desc="Reading new file", total=total_rows//self.chunk_size + 1):
                chunk['Date'] = pd.to_datetime(chunk['Date'])
                chunk = self.ensure_columns(chunk)
                chunk = self.validate_chunk(chunk)
                processed_df = pd.concat([processed_df, chunk], ignore_index=True)
                
                # Clear memory
                del chunk
            
            # If output file exists, merge with it
            if os.path.exists(self.output_file):
                logging.info("Merging with existing data...")
                os.replace(self.output_file, temp_backup)
                
                # Read existing file with progress bar
                existing_reader = pd.read_csv(temp_backup, chunksize=self.chunk_size)
                existing_df = pd.DataFrame()
                
                for chunk in tqdm(existing_reader, desc="Reading existing file"):
                    chunk['Date'] = pd.to_datetime(chunk['Date'])
                    chunk = self.ensure_columns(chunk)
                    existing_df = pd.concat([existing_df, chunk], ignore_index=True)
                    del chunk
                
                # Merge dataframes
                logging.info("Combining data...")
                combined = pd.concat([existing_df, processed_df], ignore_index=True)
                combined = combined.drop_duplicates(
                    subset=['Date', 'Query', 'Page'],
                    keep='last'
                )
                combined = combined.sort_values('Date')
                
                # Write result
                logging.info("Writing combined data...")
                combined.to_csv(self.output_file, index=False)
                
                # Clear memory
                del combined
                del existing_df
            else:
                # Just write the processed data
                processed_df.to_csv(self.output_file, index=False)
            
            del processed_df
            
            if os.path.exists(temp_backup):
                os.remove(temp_backup)
            
            memory_usage = self.process.memory_info().rss / 1024 / 1024
            logging.info(f"File processed - Memory usage: {memory_usage:.2f} MB")
                
        except KeyboardInterrupt:
            logging.warning("Process interrupted by user. Restoring backup...")
            if os.path.exists(temp_backup):
                os.replace(temp_backup, self.output_file)
            raise
        except Exception as e:
            logging.error(f"Error processing {file_path}: {str(e)}")
            if os.path.exists(temp_backup):
                os.replace(temp_backup, self.output_file)
            raise

    def process_files(self):
        """Process all files efficiently."""
        files_with_dates = self.get_files_with_dates()
        if not files_with_dates:
            logging.warning("No matching files found!")
            return

        logging.info(f"Found {len(files_with_dates)} files to process")
        
        # Process first file
        first_file = files_with_dates[0]
        logging.info(f"Processing base file: {os.path.basename(first_file[0])}")
        
        df = pd.read_csv(first_file[0])
        df['Date'] = pd.to_datetime(df['Date'])
        df = self.ensure_columns(df)
        df = self.validate_chunk(df)
        df = df.drop_duplicates(subset=['Date', 'Query', 'Page'])
        df.to_csv(self.output_file, index=False)
        
        self.processed_dates.update(pd.date_range(first_file[1], first_file[2]))

        # Process remaining files with progress bar
        for file_path, start_date, end_date in tqdm(
            files_with_dates[1:],
            desc="Processing files",
            unit="file"
        ):
            self.merge_file(file_path, start_date, end_date)

        logging.info("Processing complete!")
        self.print_statistics()


def main():
    """Main entry point with configuration."""
    import argparse
    import os

    parser = argparse.ArgumentParser(description='Combine Google Search Console CSV files for a specific client')
    parser.add_argument('client', help='Domain name (e.g., example.com, mysite.com)')
    args = parser.parse_args()

    # Construct the base directory path dynamically
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # gets google-searchconsole dir
    client_dir = os.path.join(base_dir, 'data', args.client)

    if not os.path.exists(client_dir):
        logging.error(f"Client directory not found: {client_dir}")
        return

    config = Config(
        directory=client_dir,
        domain=f'www.{args.client}.com',
        chunk_size=10000,
        max_memory_percent=75.0
    )
    
    try:
        combiner = SearchConsoleDataCombiner(config)
        combiner.process_files()
    except Exception as e:
        logging.error(f"Fatal error: {str(e)}")
        raise


if __name__ == "__main__":
    main()