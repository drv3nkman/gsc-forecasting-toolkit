# GSC Forecasting Toolkit

**Predict your website's future search traffic using Prophet-powered forecasting and Google Search Console data.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)

## What Does This Do?

This toolkit fetches your historical search performance data from Google Search Console and uses **Prophet** (Facebook's forecasting library) to predict future traffic trends with:

✨ **90-day forecasts** of clicks, impressions, and CTR
📊 **Interactive visualizations** (Plotly HTML) for exploring trends
📈 **Static reports** (PNG images) for presentations
🔍 **Seasonality detection** (yearly, weekly patterns)
⚡ **Changepoint analysis** to identify trend shifts
🎯 **Cross-validation** to measure forecast accuracy

## Quick Start

### 1. Installation

```bash
git clone https://github.com/yourusername/gsc-forecasting-toolkit
cd gsc-forecasting-toolkit
pip install -r requirements.txt
```

### 2. Set Up Google Search Console API

Copy the environment template and add your OAuth credentials:

```bash
cp config/.env.example config/.env
# Edit config/.env with your CLIENT_ID and CLIENT_SECRET
```

See [SETUP.md](SETUP.md) for detailed instructions on getting OAuth credentials.

### 3. Fetch Your Data

```bash
cd src
python gsc_fetch.py --property-url https://www.yoursite.com/
```

This downloads 16 months of historical data to `data/yoursite.com/`.

### 4. Generate Forecast

```bash
python gsc_forecast.py --input ../data/www.yoursite.com/search_console_data_*.csv
```

**That's it!** Check the `outputs/` folder for your forecast reports.

## Complete Workflow

```
┌─────────────────────┐
│  1. Fetch GSC Data  │  python gsc_fetch.py --property-url https://yoursite.com/
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  2. Combine Data    │  python combine_outputs.py yoursite.com  (optional)
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  3. Forecast        │  python gsc_forecast.py --input data/yoursite/combined.csv
└──────────┬──────────┘
           │
           ▼
      ┌────────────┐
      │  Outputs/  │  • Interactive HTML dashboards
      └────────────┘  • PNG charts
                      • JSON data exports
```

## Example Outputs

### Interactive Forecast (HTML)
```
yoursite_interactive_forecast_20250113_143022.html
```
Hover over the chart to see:
- Predicted clicks with confidence intervals
- Historical vs. forecasted data
- Trend components

### Forecast Components (PNG)
```
yoursite_forecast_components_20250113_143022.png
```
Shows:
- Overall trend (up/down)
- Yearly seasonality (monthly patterns)
- Weekly seasonality (day-of-week effects)

### JSON Data Export
```
yoursite_prophet_data_20250113_143022.json
```
All forecast data in JSON format for building custom dashboards.

## Features

### Data Fetching (`gsc_fetch.py`)
- **OAuth 2.0 Authentication**: Secure browser-based login
- **Automatic Pagination**: Handles API's 25,000 row limit
- **Smart Quota Management**: Respects daily API limits
- **Checkpointing**: Resume interrupted fetches
- **16-Month History**: Maximum allowed by Google

### Forecasting (`gsc_forecast.py`)
- **Prophet Model**: Facebook's proven forecasting algorithm
- **Custom Regressors**: Accounts for holidays, marketing campaigns
- **Seasonality Detection**: Identifies yearly and weekly patterns
- **Changepoint Detection**: Spots when trends shift
- **Cross-Validation**: Measures forecast reliability
- **Configurable Horizon**: Forecast 30, 90, 180+ days ahead

### Data Processing (`combine_outputs.py`)
- **Memory Efficient**: Handles massive datasets with chunking
- **Duplicate Detection**: Removes duplicate records
- **Data Validation**: Ensures data quality
- **Progress Tracking**: Shows processing status

## Use Cases

🔮 **SEO Forecasting**: Predict traffic for next quarter
📊 **Capacity Planning**: Prepare servers for traffic spikes
💼 **Executive Reporting**: Show trends with confidence intervals
🎯 **Campaign Planning**: Identify best times to launch campaigns
📉 **Anomaly Detection**: Spot unusual traffic patterns
🏆 **Performance Goals**: Set realistic targets based on trends

## Command Reference

### Fetch Data

```bash
# Basic fetch (last 16 months)
python gsc_fetch.py --property-url https://example.com/

# Custom date range
python gsc_fetch.py --property-url https://example.com/ \
  --custom-start-date 2023-01-01

# Debug mode
python gsc_fetch.py --property-url https://example.com/ --debug
```

### Combine Multiple Files

```bash
# Combine all CSVs for a domain
python combine_outputs.py example.com
```

### Generate Forecast

```bash
# Default 90-day forecast
python gsc_forecast.py --input data/example.com/combined_data.csv

# Custom forecast horizon
python gsc_forecast.py --input data/example.com/combined_data.csv \
  --forecast-days 180

# Custom output directory
python gsc_forecast.py --input data/example.com/combined_data.csv \
  --output-dir reports/2025-Q1/

# Skip cross-validation (faster)
python gsc_forecast.py --input data/example.com/combined_data.csv --skip-cv
```

## Project Structure

```
gsc-forecasting-toolkit/
├── src/
│   ├── gsc_fetch.py          # Fetch data from Google Search Console
│   ├── gsc_forecast.py        # Generate Prophet forecasts (⭐ main feature)
│   └── combine_outputs.py     # Combine multiple CSV files
├── config/
│   └── .env.example           # OAuth credentials template
├── data/                      # Downloaded GSC data (by domain)
├── outputs/                   # Generated forecast reports
├── requirements.txt           # Python dependencies
├── README.md                  # This file
├── SETUP.md                   # Detailed setup instructions
└── LICENSE                    # MIT License
```

## Requirements

- **Python 3.8+**
- **Google Search Console API access**
- **Valid GSC property ownership** or permissions
- **At least 6 months of historical data** (for accurate forecasts)

## Documentation

- **[SETUP.md](SETUP.md)** - Detailed installation and OAuth setup
- **[QUICKSTART.md](QUICKSTART.md)** - 5-minute walkthrough with examples
- **Examples/** - Common workflows and use cases

## How It Works

1. **Data Collection**: Fetches historical search metrics (clicks, impressions, CTR, position) from Google Search Console API
2. **Data Aggregation**: Combines data by date for time series analysis
3. **Model Training**: Prophet learns from historical patterns, seasonality, and trends
4. **Forecasting**: Generates predictions with confidence intervals
5. **Visualization**: Creates interactive and static reports

## Prophet Model Details

The forecasting model includes:

- **Yearly Seasonality**: Captures annual patterns (holidays, seasons)
- **Weekly Seasonality**: Captures day-of-week effects (weekdays vs weekends)
- **Holiday Effects**: Custom regressor for major holidays
- **Marketing Spend**: Simulated regressor for campaign impacts
- **Changepoint Detection**: Automatically identifies trend shifts

## Troubleshooting

**"No access to property" error**
→ Ensure you're a verified owner in Google Search Console

**"Daily quota exceeded" error**
→ Script creates checkpoints automatically. Run again tomorrow.

**"Not enough data for forecast" error**
→ Prophet needs at least 6 months of data. Fetch more history.

**Import errors for prophet/plotly**
→ Run: `pip install -r requirements.txt`

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- **Google Search Console API** - Search performance data
- **Prophet** by Facebook - Forecasting library
- **Plotly** - Interactive visualizations
- **Python community** - Amazing ecosystem

## Support

- 📖 [Documentation](docs/)
- 🐛 [Issue Tracker](https://github.com/yourusername/gsc-forecasting-toolkit/issues)
- 💬 [Discussions](https://github.com/yourusername/gsc-forecasting-toolkit/discussions)

## Roadmap

- [ ] Add support for multiple properties in one run
- [ ] Web-based dashboard interface
- [ ] Automated email reports
- [ ] BigQuery export integration
- [ ] Advanced anomaly detection alerts
- [ ] Compare forecasts across multiple sites

---

**Made with ❤️ for the SEO and data analysis community**
