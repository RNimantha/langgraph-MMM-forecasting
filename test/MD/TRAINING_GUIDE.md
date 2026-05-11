# Model Training Guide

## ✅ Training Now Available via app/main.py

Training is now fully integrated into both **microservice** and **middleware** modes!

---

## 🎯 Training Graph Architecture

### **Training Graph** (`app/graphs/training_graph.py`)

**5 Nodes**:
1. `validate_training_input` - Validate parameters
2. `load_training_data` - Load data (demo or custom CSV)
3. `execute_model_training` - Train the model
4. `save_training_metadata` - Save metadata
5. `validate_training_output` - Verify artifact saved

**Flow**:
```
validate → load_data → execute_training → save_metadata → validate_output → END
```

---

## 🚀 Method 1: Train via MIDDLEWARE Mode

### **Basic Training (Demo Data)**

```bash
source .venv/bin/activate

export APP_MODE=middleware
export TRAIN_MODEL=meridian          # or robyn
export TRAIN_SERIES_ID=product_b_weekly
export TRAIN_FREQUENCY=W
export TRAIN_USE_DEMO_DATA=true
export TRAIN_CONFIG_JSON='{"trend_factor": 1.05, "channel_uplift": 0.02}'

python app/main.py
```

### **Training with Custom CSV**

```bash
source .venv/bin/activate

export APP_MODE=middleware
export TRAIN_MODEL=meridian
export TRAIN_FREQUENCY=W
export TRAIN_USE_DEMO_DATA=false
export TRAIN_CSV_PATH=app/data/geo_all_channels.csv
export TRAIN_MAPPING_JSON='{
  "date": "time",
  "kpi": "conversions",
  "channels": {
    "Channel0": {"spend": "Channel0_spend", "impression": "Channel0_impression"}
  },
  "controls": ["competitor_sales_control", "Promo"]
}'
export TRAIN_CONFIG_JSON='{"max_iter": 1000, "seed": 42}'

python app/main.py
```

### **Output**:
```json
{
  "run_id": "20260119_102803",
  "mode": "middleware-training",
  "training": {
    "status": "success",
    "artifact_id": "d545d338-5dae-4e0d-a326-6c6e99ee32b6",
    "model_id": "meridian",
    "metadata": {
      "artifact_location": "app/artifacts/meridian/d545d338-.../",
      "rows_trained": 60,
      "training_config": {...}
    }
  }
}
```

**Saved to**: `runs/training_{timestamp}.json`

---

## 🚀 Method 2: Train via MICROSERVICE Mode (API)

### **Step 1: Start Server**

```bash
source .venv/bin/activate

export APP_MODE=microservice
export PORT=8080
python app/main.py
```

Server starts at http://localhost:8080

### **Step 2: Train Model via API**

#### **Train with Demo Data**

```bash
curl -X POST "http://localhost:8080/train" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meridian",
    "series_id": "product_b_weekly",
    "frequency": "W",
    "use_demo_data": true,
    "config": {
      "trend_factor": 1.05,
      "channel_uplift": 0.02
    }
  }'
```

#### **Train with Custom CSV**

```bash
curl -X POST "http://localhost:8080/train" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meridian",
    "frequency": "W",
    "use_demo_data": false,
    "csv_path": "app/data/geo_all_channels.csv",
    "mapping": {
      "date": "time",
      "kpi": "conversions",
      "channels": {
        "Channel0": {
          "spend": "Channel0_spend",
          "impression": "Channel0_impression"
        },
        "Channel1": {
          "spend": "Channel1_spend",
          "impression": "Channel1_impression"
        }
      },
      "controls": ["competitor_sales_control", "Promo"]
    },
    "config": {
      "max_iter": 1000,
      "seed": 42
    }
  }'
```

### **Response**:
```json
{
  "artifact_id": "d545d338-5dae-4e0d-a326-6c6e99ee32b6",
  "model_id": "meridian",
  "status": "success",
  "metadata": {
    "artifact_id": "d545d338-5dae-4e0d-a326-6c6e99ee32b6",
    "model_id": "meridian",
    "series_id": "product_b_weekly",
    "frequency": "W",
    "artifact_location": "app/artifacts/meridian/d545d338-.../",
    "training_config": {...},
    "rows_trained": 60,
    "latency_ms": 1127.32
  }
}
```

**Save the `artifact_id`!** You'll need it to use the trained model.

---

## 📊 Using Trained Models

### **Method 1: Via API**

```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Forecast next 12 weeks",
    "series_id": "product_b_weekly",
    "horizon": 12,
    "frequency": "W",
    "model": "meridian",
    "params": {
      "artifact_id": "d545d338-5dae-4e0d-a326-6c6e99ee32b6"
    }
  }'
```

### **Method 2: Via Middleware**

```bash
export APP_MODE=middleware
export SERIES_ID=product_b_weekly
export FORECAST_MODEL=meridian
export FORECAST_HORIZON=12
export ARTIFACT_ID=d545d338-5dae-4e0d-a326-6c6e99ee32b6

python app/main.py
```

---

## 📝 Environment Variables for Training

### **Required**:
- `APP_MODE=middleware` - Run in middleware mode
- `TRAIN_MODEL` - Model type (meridian or robyn)
- `TRAIN_FREQUENCY` - D/W/M

### **For Demo Data** (Option A):
- `TRAIN_USE_DEMO_DATA=true` (default)
- `TRAIN_SERIES_ID` - Series identifier (required)

### **For Custom CSV** (Option B):
- `TRAIN_USE_DEMO_DATA=false`
- `TRAIN_CSV_PATH` - Path to CSV file (required)
- `TRAIN_MAPPING_JSON` - Column mapping JSON (required)

### **Optional**:
- `TRAIN_CONFIG_JSON` - Model-specific training parameters
- `RUN_ID` - Custom run ID (auto-generated if not set)
- `OUTPUT_DIR` - Output directory (default: runs)

---

## 🔍 List Trained Artifacts

### **Via API**:
```bash
# List Meridian artifacts
curl http://localhost:8080/artifacts/meridian

# List Robyn artifacts
curl http://localhost:8080/artifacts/robyn
```

### **Response**:
```json
{
  "model_id": "meridian",
  "count": 1,
  "artifacts": [
    {
      "artifact_id": "d545d338-5dae-4e0d-a326-6c6e99ee32b6",
      "metadata": {
        "series_id": "product_b_weekly",
        "frequency": "W",
        "created_at": "2026-01-19T10:28:04.626877",
        "params": {...}
      }
    }
  ]
}
```

### **Via File System**:
```bash
# List all Meridian artifacts
ls -la app/artifacts/meridian/

# View specific artifact
cat app/artifacts/meridian/{artifact_id}/meta.json
```

---

## ⚠️ Current Status: Mock Mode

**Important**: Currently running in **MOCK MODE**

From the logs:
```
[INFO] meridian_adapter - Meridian library not installed - using mock mode
```

### **What This Means**:
- ✅ Training workflow works
- ✅ Artifacts are saved
- ⚠️ **Models are mocked** (not real Meridian/Robyn)
- ⚠️ Predictions use enhanced baseline with trending

### **To Enable Real Meridian Training**:

1. **Install Meridian**:
```bash
source .venv/bin/activate
pip install lightweight-mmm
pip install jax jaxlib numpyro
```

2. **Disable Stub Mode**:
```bash
export MERIDIAN_STUB=false
```

3. **Update `meridian_adapter.py`** line 28:
Change `MERIDIAN_AVAILABLE = False` to detect real library

4. **Implement real training logic** in `meridian_runner.py`

---

## 📊 Complete Training Examples

### **Example 1: Train Meridian on Weekly Data**

```bash
# Middleware mode
export APP_MODE=middleware
export TRAIN_MODEL=meridian
export TRAIN_SERIES_ID=product_b_weekly
export TRAIN_FREQUENCY=W
export TRAIN_USE_DEMO_DATA=true
export TRAIN_CONFIG_JSON='{"trend_factor": 1.1, "channel_uplift": 0.03}'

python app/main.py

# Output shows artifact_id
# Use it in predictions!
```

### **Example 2: Train Robyn on Daily Data**

```bash
export APP_MODE=middleware
export TRAIN_MODEL=robyn
export TRAIN_SERIES_ID=product_a_daily
export TRAIN_FREQUENCY=D
export TRAIN_CONFIG_JSON='{"spend_multiplier": 1.2, "decay": 0.01}'

python app/main.py
```

### **Example 3: Train via API**

```bash
# Start server
export APP_MODE=microservice
python app/main.py &

# Wait for server to start
sleep 3

# Train model
curl -X POST "http://localhost:8080/train" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "meridian",
    "series_id": "product_b_weekly",
    "frequency": "W",
    "use_demo_data": true,
    "config": {
      "trend_factor": 1.05
    }
  }' | jq

# Response includes artifact_id
```

### **Example 4: Train with Custom Marketing Data**

```bash
export APP_MODE=middleware
export TRAIN_MODEL=meridian
export TRAIN_FREQUENCY=W
export TRAIN_USE_DEMO_DATA=false
export TRAIN_CSV_PATH=app/data/geo_all_channels.csv
export TRAIN_MAPPING_JSON='{
  "date": "time",
  "kpi": "conversions",
  "channels": {
    "Channel0": {"spend": "Channel0_spend", "impression": "Channel0_impression"},
    "Channel1": {"spend": "Channel1_spend", "impression": "Channel1_impression"},
    "Channel2": {"spend": "Channel2_spend", "impression": "Channel2_impression"},
    "Channel3": {"spend": "Channel3_spend", "impression": "Channel3_impression"},
    "Channel4": {"spend": "Channel4_spend", "impression": "Channel4_impression"}
  },
  "controls": ["competitor_sales_control", "sentiment_score_control", "Promo"],
  "geo": "geo"
}'

python app/main.py
```

---

## 🔄 End-to-End Workflow

### **Complete Training → Prediction Flow**

```bash
# 1. Train model
export APP_MODE=middleware
export TRAIN_MODEL=meridian
export TRAIN_SERIES_ID=product_b_weekly
export TRAIN_FREQUENCY=W
python app/main.py

# Output: artifact_id = d545d338-5dae-4e0d-a326-6c6e99ee32b6

# 2. Use trained model for prediction
unset TRAIN_MODEL  # Switch to forecast mode
export SERIES_ID=product_b_weekly
export FORECAST_MODEL=meridian
export FORECAST_HORIZON=12
export ARTIFACT_ID=d545d338-5dae-4e0d-a326-6c6e99ee32b6
python app/main.py

# Forecast uses the trained model!
```

---

## 📚 API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `POST /train` | POST | Train a model |
| `GET /artifacts/{model_id}` | GET | List trained artifacts |
| `POST /chat` | POST | Use trained model (pass artifact_id in params) |

---

## ✅ Test Results

### **Middleware Training - WORKING** ✅
```
[INFO] training_graph - Training graph compiled and ready
[INFO] training_graph - Validating training input for meridian model
[INFO] training_graph - Training data loaded: 60 rows
[INFO] training_graph - Executing meridian model training
[INFO] training_graph - Model training complete: artifact_id=d545d338-...
[INFO] training_graph - Training output validated

✅ Training results saved to: runs/training_20260119_102803.json
✅ Artifact ID: d545d338-5dae-4e0d-a326-6c6e99ee32b6
✅ Location: app/artifacts/meridian/d545d338-.../
```

**Artifact Files Created**:
- ✅ `app/artifacts/meridian/{artifact_id}/model.pkl`
- ✅ `app/artifacts/meridian/{artifact_id}/meta.json`

---

## 🎯 Summary

Training is now **fully integrated**:

✅ **Training Graph**: 5-node orchestration  
✅ **Middleware Mode**: Train via environment variables  
✅ **Microservice Mode**: Train via API endpoint  
✅ **Artifact Storage**: Saves to `app/artifacts/`  
✅ **Artifact Listing**: View trained models  
✅ **Use Trained Models**: Pass artifact_id in predictions  

**All accessible from `app/main.py`!** 🎉

---

## 📝 Quick Reference

### **Train (Middleware)**:
```bash
export APP_MODE=middleware
export TRAIN_MODEL=meridian
export TRAIN_SERIES_ID=product_b_weekly
export TRAIN_FREQUENCY=W
python app/main.py
```

### **Train (API)**:
```bash
# Start server
export APP_MODE=microservice
python app/main.py

# Train
curl -X POST http://localhost:8080/train -d '{"model":"meridian",...}'
```

### **Use Trained Model**:
```bash
# In predictions, pass artifact_id:
"params": {"artifact_id": "d545d338-..."}
```

---

**Training is now fully operational!** 🚀
