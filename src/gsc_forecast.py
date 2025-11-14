# Copyright (c) 2024 Dan MacKinnon
# Licensed under the MIT License - see LICENSE file for details

"""
Google Search Console Forecasting Tool

Uses Prophet (Facebook's forecasting library) to generate predictions for future
search traffic based on historical Google Search Console data.

Features:
- Prophet-based time series forecasting with custom regressors
- Cross-validation for model performance evaluation
- Interactive visualizations (Plotly HTML)
- Static visualizations (PNG images)
- JSON data export for custom visualizations
- Automatic seasonality detection (yearly, weekly)
- Configurable forecast horizon

Usage:
    python gsc_forecast.py --input data/example.com/combined_data.csv --forecast-days 90
"""

import pandas as pd
from prophet import Prophet
from prophet.diagnostics import cross_validation, performance_metrics
import matplotlib.pyplot as plt
import numpy as np
import os
import json
import datetime
import re
import argparse
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)


def extract_website_name(file_path: str) -> str:
    """Extract website name from file path or filename."""
    # Try to extract from path like 'data/example.com/...'
    parts = Path(file_path).parts
    for part in parts:
        if '.' in part and not part.endswith('.csv'):
            return part.replace('www.', '').replace('.com', '').replace('.', '_')

    # Fallback: try to extract from filename
    match = re.search(r'(?:www\.)?([^/_]+)\.com', file_path)
    if match:
        return match.group(1)

    # Final fallback: use a generic name
    return 'forecast'


def prepare_data(input_file: str) -> tuple:
    """Load and prepare GSC data for Prophet forecasting."""
    logging.info(f"Loading data from {input_file}")
    df = pd.read_csv(input_file)

    # Prepare your data
    df['Date'] = pd.to_datetime(df['Date'])

    # Handle CTR column - support both string and numeric formats
    try:
        # First try string format (e.g., "15%")
        df['CTR'] = df['CTR'].str.rstrip('%').astype('float') / 100.0
    except (AttributeError, ValueError):
        try:
            # Then try direct numeric format
            df['CTR'] = pd.to_numeric(df['CTR'], errors='coerce')
        except Exception:
            logging.warning("Could not process CTR column, it will be excluded from analysis")
            df['CTR'] = np.nan

    # Convert other columns
    df['Clicks'] = pd.to_numeric(df['Clicks'], errors='coerce')
    df['Impressions'] = pd.to_numeric(df['Impressions'], errors='coerce')
    df['Position'] = pd.to_numeric(df['Position'], errors='coerce')

    # Aggregate by date
    df_daily = df.groupby('Date').agg({
        'Clicks': 'sum',
        'Impressions': 'sum',
        'CTR': 'mean',
        'Position': 'mean'
    }).reset_index()

    logging.info(f"Prepared {len(df_daily)} days of data from {df_daily['Date'].min()} to {df_daily['Date'].max()}")

    return df_daily


def create_regressors(df: pd.DataFrame, future_dates: pd.DataFrame = None) -> pd.DataFrame:
    """Create custom regressors for the model (holidays, marketing spend patterns)."""
    dates = future_dates['ds'] if future_dates is not None else df['ds']

    regressor_df = pd.DataFrame({
        'ds': dates,
        'holiday': 0,
        'marketing_spend': 1000
    })

    # Add holiday regressor (weekends + major US holidays)
    major_holidays = pd.to_datetime([
        '2023-01-01', '2023-07-04', '2023-11-23', '2023-12-25',
        '2024-01-01', '2024-07-04', '2024-11-28', '2024-12-25',
        '2025-01-01', '2025-07-04', '2025-11-27', '2025-12-25'
    ])

    regressor_df['holiday'] = (
        (regressor_df['ds'].dt.dayofweek >= 5) |  # Weekends
        (regressor_df['ds'].isin(major_holidays))
    ).astype(int)

    # Add marketing spend regressor (seasonal pattern)
    regressor_df['marketing_spend'] = 1000 + 500 * np.sin(regressor_df['ds'].dt.month * np.pi / 6)

    # Add campaign spikes (common retail seasons)
    campaign_dates = pd.to_datetime([
        '2023-11-24', '2023-12-15', '2024-02-14', '2024-11-29', '2024-12-15',
        '2025-02-14', '2025-11-28', '2025-12-15'
    ])
    regressor_df.loc[regressor_df['ds'].isin(campaign_dates), 'marketing_spend'] += 2000

    return regressor_df


def train_model(df_prophet: pd.DataFrame) -> Prophet:
    """Train Prophet model with custom regressors."""
    logging.info("Training Prophet model...")

    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=True,
        daily_seasonality=False
    )

    # Add custom regressors
    model.add_regressor('holiday')
    model.add_regressor('marketing_spend')

    model.fit(df_prophet)
    logging.info("Model training complete")

    return model


def generate_forecast(model: Prophet, df_prophet: pd.DataFrame, forecast_days: int) -> pd.DataFrame:
    """Generate forecast for specified number of days."""
    logging.info(f"Generating {forecast_days}-day forecast...")

    # Create future dataframe
    future = model.make_future_dataframe(periods=forecast_days)

    # Create regressors for future dates
    future_regressor = create_regressors(df_prophet, future)

    # Merge future with regressor data
    future = future.merge(future_regressor, on='ds', how='left')

    # Make predictions
    forecast = model.predict(future)

    logging.info("Forecast generation complete")
    return forecast


def create_visualizations(forecast: pd.DataFrame, df_prophet: pd.DataFrame,
                         model: Prophet, output_dir: Path, website_name: str,
                         timestamp: str):
    """Generate all visualization outputs (HTML, PNG, JSON)."""
    logging.info("Creating visualizations...")

    # Figure 1: Interactive Daily Clicks Forecast
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=forecast['ds'], y=forecast['yhat'], name='Forecast', mode='lines'))
    fig.add_trace(go.Scatter(x=forecast['ds'], y=forecast['yhat_upper'],
                            name='Upper Bound', line=dict(dash='dash'), mode='lines'))
    fig.add_trace(go.Scatter(x=forecast['ds'], y=forecast['yhat_lower'],
                            name='Lower Bound', line=dict(dash='dash'), mode='lines'))
    fig.add_trace(go.Scatter(x=df_prophet['ds'], y=df_prophet['y'],
                            name='Actual', mode='markers'))

    fig.update_layout(
        title='Daily Clicks Forecast',
        xaxis_title='Date',
        yaxis_title='Clicks',
        hovermode='x unified'
    )
    html_file = output_dir / f'{website_name}_interactive_forecast_{timestamp}.html'
    fig.write_html(str(html_file))
    logging.info(f"Created {html_file.name}")

    # Figure 2: Interactive Forecast Components
    fig_components = make_subplots(rows=3, cols=1,
                                   subplot_titles=['Trend', 'Yearly Seasonality', 'Weekly Seasonality'])

    fig_components.add_trace(go.Scatter(x=forecast['ds'], y=forecast['trend'], name='Trend'), row=1, col=1)
    fig_components.add_trace(go.Scatter(x=forecast['ds'], y=forecast['yearly'], name='Yearly'), row=2, col=1)
    fig_components.add_trace(go.Scatter(x=forecast['ds'], y=forecast['weekly'], name='Weekly'), row=3, col=1)

    fig_components.update_layout(height=900, title_text='Forecast Components', showlegend=False)
    components_file = output_dir / f'{website_name}_interactive_components_{timestamp}.html'
    fig_components.write_html(str(components_file))
    logging.info(f"Created {components_file.name}")

    # Figure 3: Daily Clicks Forecast (Static)
    plt.figure(figsize=(12, 6))
    plt.plot(forecast['ds'], forecast['yhat'], label='Forecast')
    plt.fill_between(forecast['ds'], forecast['yhat_lower'], forecast['yhat_upper'], alpha=0.3)
    plt.plot(df_prophet['ds'], df_prophet['y'], 'ro', alpha=0.3, label='Actual')
    plt.title('Daily Clicks Forecast')
    plt.xlabel('Date')
    plt.ylabel('Clicks')
    plt.legend()
    static_forecast_file = output_dir / f'{website_name}_daily_clicks_forecast_{timestamp}.png'
    plt.savefig(str(static_forecast_file))
    plt.close()
    logging.info(f"Created {static_forecast_file.name}")

    # Figure 4: Forecast Components (Static)
    components = ['trend', 'yearly', 'weekly']
    fig, axes = plt.subplots(len(components), 1, figsize=(12, 8), sharex=True)
    for i, component in enumerate(components):
        axes[i].plot(forecast['ds'], forecast[component])
        axes[i].set_title(component.capitalize())
    axes[-1].set_xlabel('Date')
    plt.tight_layout()
    static_components_file = output_dir / f'{website_name}_forecast_components_{timestamp}.png'
    plt.savefig(str(static_components_file))
    plt.close()
    logging.info(f"Created {static_components_file.name}")

    # Figure 5: Forecast with Changepoints
    plt.figure(figsize=(12, 6))
    plt.plot(forecast['ds'], forecast['yhat'], label='Forecast')
    plt.plot(df_prophet['ds'], df_prophet['y'], 'ro', alpha=0.3, label='Actual')
    for cp in model.changepoints:
        plt.axvline(cp, color='r', linestyle='--', alpha=0.6)
    plt.title('Forecast with Changepoints')
    plt.xlabel('Date')
    plt.ylabel('Clicks')
    plt.legend()
    changepoints_file = output_dir / f'{website_name}_forecast_with_changepoints_{timestamp}.png'
    plt.savefig(str(changepoints_file))
    plt.close()
    logging.info(f"Created {changepoints_file.name}")


def perform_cross_validation(model: Prophet, output_dir: Path, website_name: str, timestamp: str):
    """Perform cross-validation and save results."""
    logging.info("Performing cross-validation (this may take a while)...")

    try:
        initial = '365 days'
        period = '30 days'
        horizon = '90 days'
        df_cv = cross_validation(model, initial=initial, period=period, horizon=horizon)
        df_p = performance_metrics(df_cv)

        logging.info(f"Cross-validation performance metrics (initial={initial}, period={period}, horizon={horizon}):")
        logging.info(f"\n{df_p}")

        # Plot cross-validation results
        plt.figure(figsize=(10, 6))
        if 'horizon' in df_cv.columns:
            x = df_cv['horizon']
        else:
            x = range(len(df_cv))

        numeric_columns = df_cv.select_dtypes(include=[np.number]).columns
        if len(numeric_columns) > 0:
            y_column = numeric_columns[0]
            y = df_cv[y_column]
            ylabel = y_column.upper()
            plt.plot(x, y, 'b.')
            plt.xlabel('Forecast Horizon')
            plt.ylabel(ylabel)
            plt.title(f'Cross-validation {ylabel}')
            cv_file = output_dir / f'{website_name}_cross_validation_{ylabel.lower()}_{timestamp}.png'
            plt.savefig(str(cv_file))
            logging.info(f"Created {cv_file.name}")
        plt.close()

        return df_cv
    except Exception as e:
        logging.warning(f"Cross-validation failed: {e}")
        return None


def save_json_data(forecast: pd.DataFrame, df_prophet: pd.DataFrame,
                   model: Prophet, df_cv: pd.DataFrame, output_dir: Path,
                   website_name: str, timestamp: str, input_file: str):
    """Save all forecast data to JSON for custom visualizations."""
    logging.info("Saving JSON data...")

    all_data = {
        'daily_forecast': {
            'dates': forecast['ds'].dt.strftime('%Y-%m-%d').tolist(),
            'forecast': forecast['yhat'].tolist(),
            'lower_bound': forecast['yhat_lower'].tolist(),
            'upper_bound': forecast['yhat_upper'].tolist(),
            'actual': df_prophet['y'].tolist()
        },
        'components': {
            'dates': forecast['ds'].dt.strftime('%Y-%m-%d').tolist(),
            'trend': forecast['trend'].tolist(),
            'yearly': forecast['yearly'].tolist(),
            'weekly': forecast['weekly'].tolist()
        },
        'changepoints': {
            'dates': forecast['ds'].dt.strftime('%Y-%m-%d').tolist(),
            'forecast': forecast['yhat'].tolist(),
            'actual': df_prophet['y'].tolist(),
            'changepoints': [cp.strftime('%Y-%m-%d') for cp in model.changepoints]
        },
        'metadata': {
            'website': website_name,
            'timestamp': timestamp,
            'input_file': input_file
        }
    }

    if df_cv is not None:
        all_data['cross_validation'] = {
            'ds': df_cv['ds'].dt.strftime('%Y-%m-%d').tolist(),
            'y': df_cv['y'].tolist(),
            'yhat': df_cv['yhat'].tolist()
        }

    json_file = output_dir / f'{website_name}_prophet_data_{timestamp}.json'
    with open(str(json_file), 'w') as f:
        json.dump(all_data, f, indent=2)

    logging.info(f"Created {json_file.name}")


def print_analysis(forecast: pd.DataFrame, model: Prophet):
    """Print analysis of forecast components and patterns."""
    logging.info("\n" + "="*60)
    logging.info("FORECAST ANALYSIS")
    logging.info("="*60)

    # Detected changepoints
    logging.info(f"\nDetected changepoints ({len(model.changepoints)}):")
    for cp in model.changepoints[:5]:  # Show first 5
        logging.info(f"  - {cp.strftime('%Y-%m-%d')}")
    if len(model.changepoints) > 5:
        logging.info(f"  ... and {len(model.changepoints) - 5} more")

    # Weekly seasonality
    weekly_seasonality = forecast['weekly'].iloc[-7:].values
    weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    logging.info("\nWeekly seasonality pattern:")
    for day, effect in zip(weekdays, weekly_seasonality):
        logging.info(f"  {day}: {effect:+.2f}")

    # Yearly seasonality
    yearly_seasonality = forecast['yearly'].iloc[-365:].values if len(forecast) >= 365 else forecast['yearly'].values
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    month_effects = [yearly_seasonality[i::30].mean() for i in range(min(12, len(yearly_seasonality)//30))]
    logging.info("\nYearly seasonality pattern:")
    for month, effect in zip(months[:len(month_effects)], month_effects):
        logging.info(f"  {month}: {effect:+.2f}")

    # Regressor effects
    logging.info("\nRegressor effects:")
    for regressor in ['holiday', 'marketing_spend']:
        if regressor in forecast.columns:
            effect = forecast[regressor].mean()
            logging.info(f"  {regressor}: {effect:.2f}")


def main():
    """Main entry point for the forecasting tool."""
    parser = argparse.ArgumentParser(
        description='Google Search Console Forecasting Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic forecast with default 90-day horizon
  python gsc_forecast.py --input data/example.com/combined_data.csv

  # Custom forecast horizon
  python gsc_forecast.py --input data/example.com/combined_data.csv --forecast-days 180

  # Custom output directory
  python gsc_forecast.py --input data/example.com/combined_data.csv --output-dir custom_reports/

  # Skip cross-validation (faster)
  python gsc_forecast.py --input data/example.com/combined_data.csv --skip-cv
        """
    )

    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='Path to the combined GSC CSV file'
    )
    parser.add_argument(
        '--forecast-days',
        type=int,
        default=90,
        help='Number of days to forecast into the future (default: 90)'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='outputs',
        help='Directory to save forecast outputs (default: outputs/)'
    )
    parser.add_argument(
        '--skip-cv',
        action='store_true',
        help='Skip cross-validation (faster but no performance metrics)'
    )

    args = parser.parse_args()

    # Validate input file
    if not os.path.exists(args.input):
        logging.error(f"Input file not found: {args.input}")
        return

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Extract website name
    website_name = extract_website_name(args.input)
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')

    logging.info(f"Starting forecast for website: {website_name}")

    # Prepare data
    df_daily = prepare_data(args.input)

    # Prepare for Prophet
    df_prophet = df_daily.rename(columns={'Date': 'ds', 'Clicks': 'y'})

    # Create and merge regressors
    df_regressor = create_regressors(df_prophet)
    df_prophet = df_prophet.merge(df_regressor, on='ds', how='left')

    # Train model
    model = train_model(df_prophet)

    # Generate forecast
    forecast = generate_forecast(model, df_prophet, args.forecast_days)

    # Create visualizations
    create_visualizations(forecast, df_prophet, model, output_dir, website_name, timestamp)

    # Perform cross-validation (optional)
    df_cv = None
    if not args.skip_cv:
        df_cv = perform_cross_validation(model, output_dir, website_name, timestamp)

    # Save JSON data
    save_json_data(forecast, df_prophet, model, df_cv, output_dir, website_name, timestamp, args.input)

    # Print analysis
    print_analysis(forecast, model)

    # Summary
    logging.info("\n" + "="*60)
    logging.info("FORECAST COMPLETE")
    logging.info("="*60)
    logging.info(f"Website: {website_name}")
    logging.info(f"Forecast horizon: {args.forecast_days} days")
    logging.info(f"Output directory: {output_dir}")
    logging.info("\nGenerated files:")
    logging.info("  - Interactive HTML visualizations (Plotly)")
    logging.info("  - Static PNG images (matplotlib)")
    logging.info("  - JSON data export for custom visualizations")
    if df_cv is not None:
        logging.info("  - Cross-validation performance metrics")
    logging.info(f"\nAll files prefixed with: {website_name}_")


if __name__ == "__main__":
    main()
