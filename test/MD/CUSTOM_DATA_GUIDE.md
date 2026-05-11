# Custom Data Guide

## 🎯 Quick Start: Using Your Own Data

The system now **automatically loads any CSV file** you add to `app/data/`!

### Step-by-Step Guide

#### 1. **Prepare Your CSV File**

Create a CSV with two columns: `date` and `value`

```csv
date,value
2024-01-01,1500
2024-01-08,1650
2024-01-15,1580
2024-01-22,1720
2024-01-29,1680
```

**Requirements:**
- ✅ Column named `date` (ISO format: YYYY-MM-DD)
- ✅ Column named `value` (numeric)
- ✅ At least 3 data points (30+ recommended)
- ✅ No null/NaN values
- ✅ Dates in ascending order (auto-sorted if not)

#### 2. **Validate Your CSV** (Optional but Recommended)

```bash
python scripts/validate_csv.py path/to/your/data.csv --verbose
```

**Output:**
```
============================================================
Validating: your_data.csv
============================================================

✅ All checks passed!

Data Preview:
  Rows: 52
  Date range: 2024-01-01 to 2024-12-31
  Value range: 1200.00 to 2500.00
```

#### 3. **Copy to Data Folder**

```bash
cp your_data.csv app/data/
```

**That's it!** The file is now automatically loaded.

#### 4. **Use It in Forecasts**

The `series_id` is your **filename without .csv**:

```bash
# If your file is "sales_2024.csv", series_id is "sales_2024"

curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Forecast for next 12 weeks",
    "series_id": "sales_2024",
    "horizon": 12,
    "frequency": "W",
    "model": "baseline"
  }'
```

## 📊 **Example: Adding Monthly Sales Data**

### Your CSV (`monthly_sales.csv`):

```csv
date,value
2023-01-01,12500
2023-02-01,13200
2023-03-01,11800
2023-04-01,14500
2023-05-01,15200
2023-06-01,13800
2023-07-01,16500
2023-08-01,15900
2023-09-01,17200
2023-10-01,16800
2023-11-01,18500
2023-12-01,19200
```

### Validate:

```bash
python scripts/validate_csv.py monthly_sales.csv --verbose
```

### Copy:

```bash
cp monthly_sales.csv app/data/
```

### Use:

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Forecast sales for next 6 months",
    "series_id": "monthly_sales",
    "horizon": 6,
    "frequency": "M",
    "model": "baseline"
  }'
```

### Response:

```json
{
  "summary": "Generated forecast for monthly_sales using 1.0.0...",
  "forecast": {
    "points": [
      {"ds": "2024-01-01", "yhat": 16800.0, "yhat_lower": 14500.2, "yhat_upper": 19099.8},
      {"ds": "2024-02-01", "yhat": 18500.0, "yhat_lower": 16200.2, "yhat_upper": 20799.8},
      ...
    ],
    "table": [...],
    "provenance": {...},
    "cache": {...}
  },
  "viz": {
    "plotly_spec": {...}
  },
  "metadata": {...}
}
```

## 🔍 **Verify Your Data Was Loaded**

Check available datasets:

```bash
curl http://localhost:8000/models
```

Or in Python:

```python
from app.data.demo_data import load_demo_series

series_dict = load_demo_series()
print("Available datasets:")
for name in series_dict.keys():
    print(f"  - {name}")
```

## ⚠️ **Troubleshooting**

### Error: "Series 'xyz' not found"

**Solution:** Check that:
1. File is in `app/data/` folder
2. File has `.csv` extension
3. `series_id` matches filename (without .csv)
4. CSV passed validation

### Error: "Missing 'date' column"

**Solution:** Ensure your CSV has a column named exactly `date` (lowercase)

### Error: "Missing 'value' column"

**Solution:** Ensure your CSV has a column named exactly `value` (lowercase)

### Error: "Series too short"

**Solution:** Need at least 3 data points. Add more historical data.

### Warning: "Dates not in order"

**Info:** System auto-sorts dates, but check your source data.

## 💡 **Best Practices**

### 1. **Data Quality**

- **Clean data**: Remove outliers or handle appropriately
- **No gaps**: Fill missing dates or interpolate
- **Consistent intervals**: Daily, weekly, or monthly
- **Enough history**: 30+ points recommended

### 2. **Frequency Selection**

| Frequency | Code | Use Case |
|-----------|------|----------|
| Daily | `"D"` | Daily sales, metrics, transactions |
| Weekly | `"W"` | Weekly aggregates, reports |
| Monthly | `"M"` | Monthly revenue, subscribers |

### 3. **Naming Convention**

Use descriptive filenames:
- ✅ `sales_2024_daily.csv`
- ✅ `revenue_monthly.csv`
- ✅ `conversions_weekly.csv`
- ❌ `data.csv`
- ❌ `file1.csv`

### 4. **File Organization**

```
app/data/
├── product_a_daily.csv          # Demo data
├── product_b_weekly.csv         # Demo data
├── sales_us_daily.csv           # Your data
├── sales_eu_daily.csv           # Your data
├── revenue_monthly.csv          # Your data
└── conversions_weekly.csv       # Your data
```

## 🚀 **Advanced: Multiple Datasets**

You can have as many CSV files as you want!

```bash
# Add multiple files
cp sales_us.csv app/data/
cp sales_eu.csv app/data/
cp sales_asia.csv app/data/

# Use each one
curl -X POST "http://localhost:8000/chat" \
  -d '{"message": "Forecast US sales", "series_id": "sales_us", "horizon": 12, "frequency": "W", "model": "baseline"}'

curl -X POST "http://localhost:8000/chat" \
  -d '{"message": "Forecast EU sales", "series_id": "sales_eu", "horizon": 12, "frequency": "W", "model": "baseline"}'
```

## 📝 **CSV Template**

Copy this template to get started:

```csv
date,value
2024-01-01,100
2024-01-02,105
2024-01-03,98
2024-01-04,110
2024-01-05,107
```

Save as `my_data.csv`, copy to `app/data/`, and use with `series_id: "my_data"`!

## 🎓 **What's Next?**

Once you have your data loaded:
1. **Try different models**: baseline, meridian, robyn
2. **Adjust horizons**: Short-term vs long-term forecasts
3. **Train custom models**: Use `scripts/fit_meridian.py` or `scripts/fit_robyn.py`
4. **Compare results**: Run multiple models and compare forecasts

---

**Need Help?** Check the main [README_V1.md](README_V1.md) or [QUICKSTART.md](QUICKSTART.md)
