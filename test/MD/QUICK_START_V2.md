# Quick Start - Graph Architecture v2.0

## ✅ Refactoring Complete!

The codebase has been successfully refactored with the **ML/DS graph architecture** you requested!

---

## 🏗️ What Was Built

### **Three Separate Graphs**:

1. **Main Chat Graph** (`app/graphs/chat_graph.py`)
   - Orchestrates the entire flow
   - Routes to appropriate sub-graph

2. **ML/DS Graph** (`app/graphs/ml_ds_graph.py`) ⭐ **NEW!**
   - Executes MMM model (Meridian)
   - 5 nodes: load → execute → compute → validate → format

3. **Visualization Graph** (`app/graphs/viz_graph.py`) ⭐ **NEW!**
   - Generates Plotly charts
   - Works for both forecast and MMM

---

## 📁 New Folder Structure

```
app/
├── graphs/          ⭐ NEW - Graph implementations
├── ml_model/        ⭐ MOVED from MM_model/
├── controller/      ✅ Existing (updated)
├── service/         ✅ Existing
├── util/            ✅ Existing
├── data/            ✅ Existing
├── tools/           ✅ Existing
├── schema/          ✅ Existing
└── api/             ✅ Existing

main.py             ✅ Updated (both modes work)
```

---

## 🚀 Quick Test

### **Test 1: Forecast (Middleware)**
```bash
source .venv/bin/activate
export APP_NAME=middleware
export SERIES_ID=product_b_weekly
python main.py
```

**Result**: ✅ Works! Forecast generated with visualization

### **Test 2: Microservice Mode**
```bash
source .venv/bin/activate
export APP_NAME=microservice
python main.py

# Then in another terminal:
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "Forecast next 12 weeks", "series_id": "product_b_weekly"}'
```

### **Test 3: MMM Request** (NEW!)
```bash
curl -X POST "http://localhost:8080/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "Analyze marketing channel ROI"}'
```

This will trigger the **ML/DS graph** for MMM execution!

---

## 🔄 Execution Flow

### **MMM Request Flow**:
```
User: "Analyze channel ROI"
  ↓
Chat Graph: Route detects MMM keywords
  ↓
trigger_ml_ds_graph
  ↓
ML/DS Graph:
  load_mmm_data → execute_mmm_model → compute_roi_metrics → validate → format
  ↓
trigger_viz_graph  
  ↓
Viz Graph:
  prepare → generate_plotly → prepare_chart → validate
  ↓
synthesize_answer → audit_log → RETURN
```

---

## 📊 Key Files

| File | Purpose |
|------|---------|
| `app/graphs/chat_graph.py` | Main orchestration |
| `app/graphs/ml_ds_graph.py` | **MMM execution** |
| `app/graphs/viz_graph.py` | **Visualization** |
| `app/graphs/state_models.py` | State definitions |
| `app/controller/controller_main.py` | v2.0 API controller |
| `main.py` | Entry point (both modes) |

---

## 📚 Documentation

- **`MD/GRAPH_ARCHITECTURE_V2.md`** - Detailed architecture
- **`MD/REFACTORING_SUMMARY.md`** - What was built
- **`QUICK_START_V2.md`** - This file
- **`MD/MIDDLEWARE_GUIDE.md`** - Middleware usage

---

## ✅ Status

All requirements met:

- ✅ Separate ML/DS graph for MMM
- ✅ Visualization layer separate  
- ✅ Main graph orchestrates sub-graphs
- ✅ Proper folder structure maintained
- ✅ Middleware mode works
- ✅ Microservice mode works

**Ready to use!** 🎉

---

## 🎯 Next Steps

1. Start the server: `python main.py`
2. Test MMM: Send message with keywords like "ROI", "channel", "attribution"
3. Explore graphs in `app/graphs/`
4. Check results in `runs/` (middleware mode)

Happy forecasting! 🚀
