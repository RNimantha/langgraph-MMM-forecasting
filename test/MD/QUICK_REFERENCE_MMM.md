# MMM Quick Reference Guide

## 🚀 Quick Start (3 Steps)

### Step 1: Auto-Detect Columns

```bash
curl -X POST http://localhost:8080/mmm/suggest-mapping \
  -H "Content-Type: application/json" \
  -d '{"csv_path": "your_data.csv"}'
```

### Step 2: Load Data

```bash
curl -X POST http://localhost:8080/mmm/load-data \
  -H "Content-Type: application/json" \
  -d '{
    "csv_path": "your_data.csv",
    "mapping": {
      "date": "time",
      "kpi": "conversions",
      "channels": {
        "facebook": {"spend": "fb_spend"},
        "google": {"spend": "google_spend"}
      }
    }
  }'
```

Save the `dataset_id` from response!

### Step 3: Run Model

```bash
curl -X POST http://localhost:8080/mmm/run \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "YOUR_DATASET_ID",
    "config": {"max_iter": 1000, "seed": 42}
  }'
```

Save the `job_id` from response!

### Step 4: Get Results

```bash
# Check status
curl http://localhost:8080/mmm/status/YOUR_JOB_ID

# Get results (after model completes)
curl http://localhost:8080/mmm/results/YOUR_JOB_ID
```

---

## 📋 Mapping Template

### Minimal (Required Fields Only)

```json
{
  "date": "date_column_name",
  "kpi": "kpi_column_name",
  "channels": {
    "channel_name": {
      "spend": "spend_column_name"
    }
  }
}
```

### Complete (All Fields)

```json
{
  "date": "time",
  "kpi": "conversions",
  "geo": "region",
  "channels": {
    "facebook": {
      "spend": "fb_spend",
      "impressions": "fb_impressions",
      "clicks": "fb_clicks"
    },
    "google": {
      "spend": "google_spend"
    }
  },
  "controls": ["promo_flag", "competitor_price"],
  "options": {
    "strict_channels": true,
    "strict_optional": false,
    "strict_controls": false
  }
}
```

---

## 🎛️ Validation Modes

### Default (Recommended)
```json
{"options": {"strict_channels": true, "strict_optional": false, "strict_controls": false}}
```
- ✅ Errors if channel spend missing
- ⚠️ Warns if impressions/clicks missing
- ⚠️ Warns if controls missing

### Strict (All Required)
```json
{"options": {"strict_channels": true, "strict_optional": true, "strict_controls": true}}
```
- ❌ Errors on any missing field

### Lenient (Best Effort)
```json
{"options": {"strict_channels": false, "strict_optional": false, "strict_controls": false}}
```
- ⚠️ Warns on everything, continues

---

## 🔍 What Gets Cleaned Automatically

| Issue | How It's Handled |
|-------|------------------|
| `Unnamed: 0` column | ✅ Dropped |
| `"1,234.56"` in spend | ✅ Parsed as `1234.56` |
| `"$500.00"` in spend | ✅ Parsed as `500.00` |
| Missing spend values | ✅ Filled with `0` |
| Invalid dates | ✅ Dropped with warning |
| Duplicate rows | ✅ Removed (kept last) |
| Extra columns | ✅ Dropped (tracked) |

---

## 📊 Response Fields

### schema_summary

```json
{
  "rows": 6240,
  "columns": ["date", "kpi", "channel0_spend", ...],
  "date_range": {"start": "2021-01-01", "end": "2023-12-31"},
  "channels": ["channel0", "channel1"],
  "controls": ["promo_flag"],
  "has_geo": true,
  "columns_used": ["time", "conversions", "Channel0_spend", ...],
  "columns_dropped": ["extra_col1", "extra_col2"],
  "warnings": [
    "Dropped 1 unnamed/index columns",
    "Channel 'facebook' spend: 12.3% missing values (filled with 0)"
  ],
  "inferred_frequency": "weekly",
  "strictness": {
    "strict_channels": true,
    "strict_optional": false,
    "strict_controls": false
  }
}
```

---

## 🐛 Common Errors & Solutions

### Error: "Date column 'X' not found"
**Solution:** Check exact column name (case-sensitive)
```bash
head -1 your_data.csv  # See actual column names
```

### Error: "No valid channel spend columns found"
**Solution:** Ensure at least one channel has valid spend column
```json
{
  "channels": {
    "facebook": {"spend": "fb_spend"}  // Must exist in CSV
  }
}
```

### Error: "Dataset too small after cleaning"
**Solution:** Check warnings to see why rows were dropped
- Invalid dates?
- Null KPI values?
- Review data quality

### Warning: "High percentage of missing values"
**Solution:** 
- Review source data quality
- Consider different columns
- Pre-fill missing values in source

---

## 🎨 Visualization

After getting results, visualize with Python:

```python
import requests
import plotly.graph_objects as go

# Get results
response = requests.get('http://localhost:8080/mmm/results/JOB_ID')
result = response.json()

# Display chart
fig = go.Figure(result['viz']['plotly_spec'])
fig.show()

# Or save to HTML
fig.write_html('mmm_results.html')
```

---

## 📞 API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/mmm/suggest-mapping` | POST | Auto-detect columns |
| `/mmm/load-data` | POST | Load & prepare data |
| `/mmm/run` | POST | Train MMM model |
| `/mmm/status/{job_id}` | GET | Check job status |
| `/mmm/results/{job_id}` | GET | Get MMM results |
| `/mmm/health` | GET | Health check |

---

## ⚡ Performance

- **Auto-mapping:** < 100ms
- **Data loading:** 50-200ms
- **Model training:** 1-15 minutes (depends on data size)
- **Results retrieval:** < 50ms (cached)

---

## ✅ Testing

```bash
# Run all tests
pytest tests/ -v

# Run only data reader tests
pytest tests/test_data_reader_robust.py -v

# Run only MMM endpoint tests
pytest tests/test_mmm_endpoints.py -v
```

**Expected:** 69 tests passing

---

## 📚 More Information

- **`MMM_DATA_PREP_GUIDE.md`** - Detailed user guide
- **`MMM_API_USAGE.md`** - Complete API documentation
- **`REAL_MERIDIAN_INTEGRATION.md`** - Meridian model details
- **`MMM_ROBUST_DATA_PREP_SUMMARY.md`** - Technical summary

---

**Status:** ✅ Production Ready  
**Last Updated:** 2026-01-15  
**Tests:** 69/69 passing
