# Data Folder

This folder contains the CSV data files used by the forecasting application.

## 🔄 **Auto-Loading CSV Files**

**The system now automatically discovers and loads ALL CSV files in this folder!**

Simply drop any CSV file here and it will be available for forecasting. No code changes needed!

## 📋 **CSV Format Requirements**

Your CSV **must** have these columns:

| Column | Type | Description | Example |
|--------|------|-------------|---------|
| `date` | Date/Datetime | Date in ISO format (YYYY-MM-DD) | 2023-01-01 |
| `value` | Numeric | The time series value (float/int) | 100.5 |

**Example CSV:**
```csv
date,value
2023-01-01,100.5
2023-01-02,102.3
2023-01-03,98.7
2023-01-04,105.2
```

## ✅ **Validation**

Before using a CSV file, validate it:

```bash
python scripts/validate_csv.py path/to/your/data.csv --verbose
```

This checks for:
- ✅ Required columns (`date`, `value`)
- ✅ No null/NaN values
- ✅ Valid date formats
- ✅ Numeric values
- ✅ Minimum 3 data points (recommended: 30+)
- ⚠️  Date ordering (auto-sorted if needed)
- ⚠️  Duplicate dates
- ⚠️  Irregular spacing

## 📊 **Included Demo Datasets**

### product_a_daily.csv
- **Frequency**: Daily (D)
- **Records**: 120 days
- **Start Date**: 2023-01-01
- **Use case**: Daily sales/metrics

### product_b_weekly.csv
- **Frequency**: Weekly (W)
- **Records**: 60 weeks
- **Start Date**: 2023-01-01
- **Use case**: Weekly aggregates

## 🚀 **Adding Your Own Data**

### Step 1: Prepare Your CSV

Create a CSV file with `date` and `value` columns:

```csv
date,value
2024-01-01,1500
2024-01-08,1650
2024-01-15,1580
```

### Step 2: Validate (Optional but Recommended)

```bash
python scripts/validate_csv.py my_sales_data.csv --verbose
```

### Step 3: Copy to Data Folder

```bash
cp my_sales_data.csv app/data/
```

### Step 4: Use It!

```bash
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Forecast for next 12 weeks",
    "series_id": "my_sales_data",
    "horizon": 12,
    "frequency": "W",
    "model": "baseline"
  }'
```

The `series_id` is the **filename without .csv** extension.

## 🔧 **Regenerating Demo Data**

To regenerate the included demo datasets with new synthetic data:

```bash
python scripts/generate_csv_data.py
```

## ⚠️ **Common Issues**

| Issue | Solution |
|-------|----------|
| "Missing 'date' column" | Ensure your CSV has a column named exactly `date` |
| "Missing 'value' column" | Ensure your CSV has a column named exactly `value` |
| "Invalid date format" | Use ISO format: YYYY-MM-DD |
| "value must be numeric" | Remove any text/symbols from value column |
| "Series too short" | Need at least 3 data points (30+ recommended) |
| Dates not in order | Auto-sorted, but check your source data |

## 💡 **Tips for Best Results**

1. **More data is better**: 30+ points recommended for quality forecasts
2. **Regular intervals**: Daily, weekly, or monthly works best
3. **No gaps**: Fill missing dates or use interpolation
4. **Clean data**: Remove outliers or handle them appropriately
5. **Consistent frequency**: Don't mix daily and weekly in one series

## 📁 **File Organization**

```
app/data/
├── product_a_daily.csv      # Demo: Daily data
├── product_b_weekly.csv     # Demo: Weekly data
├── your_custom_data.csv     # Your data here!
└── README.md                # This file
```

## 🔍 **How It Works**

The system:
1. Scans `app/data/` for all `.csv` files
2. Validates each file (checks columns, dates, values)
3. Loads valid files into memory
4. Makes them available via their filename (without .csv)
5. Caches data hashes for efficient caching

Any CSV that passes validation is automatically available for forecasting!
