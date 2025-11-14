# Setup Guide

Complete guide to set up the GSC Forecasting Toolkit and generate your first traffic forecast in under 15 minutes.

## Prerequisites

- Python 3.8 or higher
- A website verified in Google Search Console
- At least 6 months of historical data (for accurate forecasts)
- Basic command line knowledge

## Step 1: Installation

### Clone the Repository

```bash
git clone https://github.com/yourusername/gsc-forecasting-toolkit
cd gsc-forecasting-toolkit
```

### Set Up Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- Google API libraries (authentication, Search Console API)
- Prophet (forecasting engine)
- Pandas (data processing)
- Plotly & Matplotlib (visualizations)
- Other utilities

## Step 2: Google Search Console API Setup

### Enable the API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select existing)
3. Enable the "Google Search Console API":
   - Navigate to "APIs & Services" → "Library"
   - Search for "Search Console API"
   - Click "Enable"

### Create OAuth Credentials

1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth client ID"
3. If prompted, configure the OAuth consent screen:
   - User Type: External
   - App name: "My GSC Forecasting Toolkit"
   - User support email: your email
   - Add your email to "Test users"
   - Scopes: Click "Add or Remove Scopes" and add:
     - `https://www.googleapis.com/auth/webmasters.readonly`
4. Back to credentials:
   - Application type: "Desktop app"
   - Name: "GSC Desktop Client"
   - Click "Create"
5. Download the JSON file
6. Rename it to `direct_client_secrets.json`
7. Place it in the `config/` directory

### Configure Environment Variables

```bash
cd config
cp .env.example .env
```

Edit `.env` and add your credentials from the JSON file:

```bash
CLIENT_ID=your-client-id-from-json-file.apps.googleusercontent.com
CLIENT_SECRET=your-client-secret-from-json-file
```

## Step 3: Fetch Your GSC Data

### Basic Fetch (Last 16 Months)

```bash
cd ../src
python gsc_fetch.py --property-url https://www.yoursite.com/
```

This will:
1. Open your browser for authentication (one-time OAuth flow)
2. Fetch up to 16 months of historical data
3. Save CSV files to `../data/yoursite.com/`

**Example output:**
```
2025-01-13 14:30:15 - INFO - Fetching data from 2023-09-01 to 2025-01-12
2025-01-13 14:30:22 - INFO - Fetched 25000 rows
2025-01-13 14:30:25 - INFO - Data saved to ../data/www.yoursite.com/search_console_data_www.yoursite.com_2023-09-01_to_2025-01-12.csv
```

### Custom Date Range

```bash
python gsc_fetch.py \
  --property-url https://www.yoursite.com/ \
  --custom-start-date 2024-01-01
```

### Verify the Output

```bash
ls -lh ../data/www.yoursite.com/
```

You should see CSV files like:
```
search_console_data_www.yoursite.com_2023-09-01_to_2025-01-12.csv
```

## Step 4: (Optional) Combine Multiple Files

If you fetched data in multiple date ranges, combine them:

```bash
python combine_outputs.py yoursite.com
```

This creates:
```
../data/yoursite.com/www.yoursite.com_combined_search_console_data.csv
```

## Step 5: Generate Your Forecast

### Basic Forecast (90 days)

```bash
python gsc_forecast.py --input ../data/www.yoursite.com/search_console_data_*.csv
```

**What happens:**
1. Loads your historical data
2. Trains Prophet model (learns patterns, seasonality, trends)
3. Generates 90-day forecast with confidence intervals
4. Creates visualizations (HTML + PNG)
5. Exports JSON data
6. Performs cross-validation to measure accuracy

**Example output:**
```
2025-01-13 14:35:10 - INFO - Starting forecast for website: yoursite
2025-01-13 14:35:11 - INFO - Loaded 480 days of data from 2023-09-01 to 2025-01-12
2025-01-13 14:35:15 - INFO - Training Prophet model...
2025-01-13 14:35:42 - INFO - Model training complete
2025-01-13 14:35:43 - INFO - Generating 90-day forecast...
2025-01-13 14:35:45 - INFO - Created yoursite_interactive_forecast_20250113_143545.html
2025-01-13 14:35:46 - INFO - Created yoursite_interactive_components_20250113_143545.html
2025-01-13 14:35:47 - INFO - Created yoursite_daily_clicks_forecast_20250113_143545.png
...
```

### Custom Forecast Horizon

```bash
# Forecast 180 days (6 months)
python gsc_forecast.py \
  --input ../data/www.yoursite.com/combined_data.csv \
  --forecast-days 180
```

### Custom Output Directory

```bash
python gsc_forecast.py \
  --input ../data/www.yoursite.com/combined_data.csv \
  --output-dir ../reports/2025-Q1/
```

### Skip Cross-Validation (Faster)

```bash
# Skip CV for quick forecasts (saves ~5-10 minutes)
python gsc_forecast.py \
  --input ../data/www.yoursite.com/combined_data.csv \
  --skip-cv
```

## Step 6: View Your Forecasts

### Interactive Visualizations (HTML)

Open in your browser:
```
outputs/yoursite_interactive_forecast_20250113_143545.html
```

Features:
- Hover to see exact values
- Zoom in/out on date ranges
- Toggle forecast components
- Download as PNG

### Static Reports (PNG)

Perfect for presentations:
```
outputs/yoursite_daily_clicks_forecast_20250113_143545.png
outputs/yoursite_forecast_components_20250113_143545.png
outputs/yoursite_forecast_with_changepoints_20250113_143545.png
```

### JSON Data Export

Build custom dashboards:
```
outputs/yoursite_prophet_data_20250113_143545.json
```

Contains:
- Daily forecast values
- Confidence intervals
- Trend components
- Seasonality patterns
- Changepoints
- Cross-validation results

## Complete Workflow Example

Here's a complete session from start to finish:

```bash
# 1. Clone and install
git clone https://github.com/yourusername/gsc-forecasting-toolkit
cd gsc-forecasting-toolkit
pip install -r requirements.txt

# 2. Configure OAuth
cp config/.env.example config/.env
# Edit config/.env with your credentials

# 3. Fetch data
cd src
python gsc_fetch.py --property-url https://www.mysite.com/

# 4. Generate forecast
python gsc_forecast.py --input ../data/www.mysite.com/search_console_data_*.csv

# 5. View results
open ../outputs/mysite_interactive_forecast_*.html
```

That's it! You now have a 90-day traffic forecast.

## Common Issues

### "Browser didn't open for authentication"

**Solution**: The authentication URL is printed in the terminal. Copy and paste it into your browser manually.

### "No module named 'google'"

**Solution**: Make sure you activated your virtual environment and ran `pip install -r requirements.txt`

### "Permission denied" on macOS

**Solution**: You may need to allow Python to access your browser:
```bash
python3 gsc_fetch.py --property-url https://yoursite.com/
```

### "Property not found"

**Solution**:
- Verify the URL matches exactly what's in Google Search Console
- Include the protocol (https://)
- Don't include trailing slashes unless GSC shows them

### "Not enough data for forecast"

**Solution**: Prophet needs at least 6 months of historical data. Fetch more:
```bash
python gsc_fetch.py --property-url https://yoursite.com/ --custom-start-date 2024-01-01
```

### Import errors for prophet/plotly

**Solution**: These are required dependencies. Install with:
```bash
pip install -r requirements.txt
```

If you get errors on Mac with ARM chip (M1/M2/M3):
```bash
# Install using conda instead
conda install -c conda-forge prophet plotly
```

## Verification Checklist

Before running in production, verify:

- [ ] API is enabled in Google Cloud Console
- [ ] OAuth credentials are created and downloaded
- [ ] `config/direct_client_secrets.json` exists
- [ ] `config/.env` file exists with valid credentials
- [ ] You can access the property in Google Search Console
- [ ] Virtual environment is activated
- [ ] All dependencies are installed (`pip list | grep prophet`)
- [ ] Test fetch completes successfully
- [ ] Test forecast generates without errors

## Advanced Configuration

### Multiple Properties

Fetch and forecast multiple sites:

```bash
# Site 1
python gsc_fetch.py --property-url https://site1.com/
python gsc_forecast.py --input ../data/www.site1.com/*.csv

# Site 2
python gsc_fetch.py --property-url https://site2.com/
python gsc_forecast.py --input ../data/www.site2.com/*.csv
```

### Automated Forecasts

Set up a cron job (Linux/Mac) or Task Scheduler (Windows):

```bash
# Daily data fetch + weekly forecast
# Edit crontab: crontab -e

# Fetch data daily at 2am
0 2 * * * cd /path/to/gsc-forecasting-toolkit/src && ./venv/bin/python gsc_fetch.py --property-url https://yoursite.com/

# Generate forecast weekly on Mondays at 3am
0 3 * * 1 cd /path/to/gsc-forecasting-toolkit/src && ./venv/bin/python gsc_forecast.py --input ../data/www.yoursite.com/combined*.csv
```

### Debug Mode

See detailed logging:

```bash
python gsc_fetch.py --property-url https://yoursite.com/ --debug
```

### Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `CLIENT_ID` | Yes | OAuth Client ID from Google Cloud |
| `CLIENT_SECRET` | Yes | OAuth Client Secret |

## Data Requirements for Accurate Forecasts

Prophet works best with:
- **Minimum**: 6 months of data
- **Recommended**: 12+ months of data
- **Ideal**: 18+ months of data

The more historical data, the better Prophet can learn:
- Yearly seasonality patterns
- Holiday effects
- Long-term trends

## Understanding Forecast Outputs

### Forecast Values
- **yhat**: Predicted value (best estimate)
- **yhat_lower**: Lower bound (worst case within 80% confidence)
- **yhat_upper**: Upper bound (best case within 80% confidence)

### Components
- **Trend**: Overall direction (up/down/flat)
- **Yearly**: Seasonal patterns (e.g., higher traffic in December)
- **Weekly**: Day-of-week effects (e.g., lower traffic on weekends)

### Changepoints
Dates where Prophet detected a significant trend shift. These could indicate:
- Algorithm updates
- Site redesigns
- Major content changes
- Marketing campaigns

## Getting Help

If you encounter issues:

1. Check the [Troubleshooting](#common-issues) section
2. Check existing [GitHub Issues](https://github.com/yourusername/gsc-forecasting-toolkit/issues)
3. Open a new issue with:
   - Error message (full traceback)
   - Steps to reproduce
   - Your Python version (`python --version`)
   - Operating system
   - Sample data (if possible)

## Security Best Practices

- ✅ Never commit `.env` file to version control
- ✅ Never commit `direct_client_secrets.json` to version control
- ✅ Use environment variables in production
- ✅ Rotate credentials regularly
- ✅ Keep dependencies updated (`pip install --upgrade -r requirements.txt`)
- ✅ Review API quota usage in Google Cloud Console
- ✅ Use service accounts for automated systems (future feature)

## What's Next?

Once setup is complete:

1. **Automate**: Set up scheduled fetches and forecasts
2. **Explore**: Try different forecast horizons (30, 90, 180 days)
3. **Customize**: Modify regressor in `gsc_forecast.py` for your specific campaigns
4. **Compare**: Forecast multiple properties and compare trends
5. **Share**: Export forecasts to PDF for stakeholder reports

## Additional Resources

- [Prophet Documentation](https://facebook.github.io/prophet/)
- [Google Search Console API Reference](https://developers.google.com/webmaster-tools/search-console-api-original)
- [QUICKSTART.md](QUICKSTART.md) - 5-minute example walkthrough
- [Examples/](examples/) - Common use cases and workflows

---

Need help? [Open an issue](https://github.com/yourusername/gsc-forecasting-toolkit/issues) or check the [docs](docs/).
