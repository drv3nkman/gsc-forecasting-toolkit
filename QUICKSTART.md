# Quickstart: 5-Minute Forecast

Get your first Prophet-powered traffic forecast in under 5 minutes (assuming you have OAuth credentials ready).

## Prerequisites Checklist

- [Python 3.8+ installed
- [ ] Google Cloud project with Search Console API enabled
- [ ] OAuth credentials downloaded (see [SETUP.md](SETUP.md#step-2-google-search-console-api-setup) if not)
- [ ] A website verified in Google Search Console
- [ ] At least 6 months of historical data

## Step 1: Install (1 minute)

```bash
git clone https://github.com/yourusername/gsc-forecasting-toolkit
cd gsc-forecasting-toolkit
pip install -r requirements.txt
```

## Step 2: Configure OAuth (30 seconds)

```bash
# Put your OAuth credentials in the config folder
cp /path/to/downloaded/credentials.json config/direct_client_secrets.json

# Set environment variables
cp config/.env.example config/.env
# Edit config/.env and add your CLIENT_ID and CLIENT_SECRET
```

## Step 3: Fetch Data (2 minutes)

```bash
cd src
python gsc_fetch.py --property-url https://www.yoursite.com/
```

**What happens**: Browser opens → You log in → Data downloads → CSV saved to `data/`

## Step 4: Generate Forecast (1-2 minutes)

```bash
python gsc_forecast.py --input ../data/www.yoursite.com/*.csv
```

**What happens**: Prophet trains → 90-day forecast generated → Reports saved to `outputs/`

## Step 5: View Results (30 seconds)

```bash
# Open interactive forecast
open ../outputs/*_interactive_forecast_*.html
```

**Done!** You now have:
- 📊 Interactive forecast with confidence intervals
- 📈 Trend and seasonality charts
- 🔍 Changepoint analysis
- 📁 JSON export for custom dashboards

---

## Complete Example Session

```bash
# Clone and install
git clone https://github.com/yourusername/gsc-forecasting-toolkit
cd gsc-forecasting-toolkit
pip install -r requirements.txt

# Configure
cp ~/Downloads/client_secret_*.json config/direct_client_secrets.json
cp config/.env.example config/.env
nano config/.env  # Add your CLIENT_ID and CLIENT_SECRET

# Fetch + Forecast
cd src
python gsc_fetch.py --property-url https://www.example.com/
python gsc_forecast.py --input ../data/www.example.com/*.csv

# View
open ../outputs/*_interactive_forecast_*.html
```

---

## Example Output Files

After running the forecast, you'll find these in `outputs/`:

```
example_interactive_forecast_20250113_143022.html      ← Open this first!
example_interactive_components_20250113_143022.html
example_daily_clicks_forecast_20250113_143022.png
example_forecast_components_20250113_143022.png
example_forecast_with_changepoints_20250113_143022.png
example_prophet_data_20250113_143022.json
```

---

## What You Get

### 1. Interactive Forecast (HTML)

**File**: `*_interactive_forecast_*.html`

Open in browser to see:
- Historical clicks vs. forecast
- Upper/lower confidence bounds
- Hover for exact values
- Zoom in/out on date ranges

### 2. Forecast Components (HTML)

**File**: `*_interactive_components_*.html`

Shows breakdown of:
- **Trend**: Overall direction
- **Yearly Seasonality**: Monthly patterns
- **Weekly Seasonality**: Day-of-week effects

### 3. Static Charts (PNG)

**Files**: `*.png`

Ready-to-use images for:
- Presentations
- Reports
- Stakeholder updates

### 4. JSON Data Export

**File**: `*_prophet_data_*.json`

Contains all forecast data for:
- Custom dashboards
- Further analysis
- Integration with other tools

---

## Common Quick Fixes

### Problem: "No module named 'prophet'"

```bash
pip install -r requirements.txt
```

### Problem: "Property not found"

Make sure the URL **exactly** matches Google Search Console:
```bash
# Include https://
python gsc_fetch.py --property-url https://www.example.com/

# Not http:// or without protocol
```

### Problem: "Not enough data"

You need at least 6 months of history:
```bash
python gsc_fetch.py --property-url https://www.example.com/ \
  --custom-start-date 2024-01-01
```

### Problem: "OAuth error"

Make sure you:
1. Enabled Search Console API in Google Cloud Console
2. Created **Desktop app** OAuth credentials
3. Added yourself as a test user in OAuth consent screen

---

## Customize Your Forecast

### Forecast horizon

```bash
# 30-day forecast (faster)
python gsc_forecast.py --input ../data/www.example.com/*.csv --forecast-days 30

# 180-day forecast (6 months ahead)
python gsc_forecast.py --input ../data/www.example.com/*.csv --forecast-days 180
```

### Skip cross-validation (faster)

```bash
python gsc_forecast.py --input ../data/www.example.com/*.csv --skip-cv
```

### Custom output directory

```bash
python gsc_forecast.py \
  --input ../data/www.example.com/*.csv \
  --output-dir ../reports/Q1-2025/
```

---

## Next Steps

1. ✅ **You're done!** You have a working forecast

2. **Explore**: Open the interactive HTML files and explore the data

3. **Automate**: Set up a cron job to run daily (see [SETUP.md](SETUP.md#automated-forecasts))

4. **Multiple sites**: Repeat for other websites you manage

5. **Share**: Export charts for stakeholder presentations

6. **Customize**: Edit `gsc_forecast.py` to add custom regressors for your marketing campaigns

---

## Understanding the Forecast

### Confidence Intervals

- **Upper bound (yhat_upper)**: Best-case scenario within 80% confidence
- **Forecast (yhat)**: Most likely outcome
- **Lower bound (yhat_lower)**: Worst-case scenario within 80% confidence

### Changepoints

Red dashed lines show where Prophet detected trend shifts. These might indicate:
- Google algorithm updates
- Site redesigns
- Major content changes
- Seasonal patterns

### Seasonality

- **Yearly**: Shows which months historically get more traffic
- **Weekly**: Shows which days of the week get more traffic

---

## Troubleshooting

For detailed troubleshooting, see [SETUP.md](SETUP.md#common-issues).

Quick checks:
```bash
# Check Python version (need 3.8+)
python --version

# Check if Prophet is installed
python -c "import prophet; print(prophet.__version__)"

# Check if data exists
ls -lh data/www.yoursite.com/

# Check if outputs were created
ls -lh outputs/
```

---

## Full Documentation

- **[README.md](README.md)** - Complete overview and feature list
- **[SETUP.md](SETUP.md)** - Detailed setup instructions
- **[Examples/](examples/)** - Common workflows and use cases

---

**That's it! You're now forecasting search traffic like a pro.** 🎉

Questions? [Open an issue](https://github.com/yourusername/gsc-forecasting-toolkit/issues)
