# Helix Setup Instructions

## ✅ Structure Complete - Setup Required

The enterprise structure is complete. Follow these steps to get it running:

---

## 🔧 Setup Steps

### **1. Navigate to helix/**
```bash
cd helix
```

### **2. Run Setup Script**
```bash
./setup.sh
```

This will:
- Create virtual environment at `helix/.venv`
- Install all dependencies
- Verify installation

### **3. Activate Virtual Environment**
```bash
source .venv/bin/activate
```

### **4. Test the Installation**
```bash
python3 -c "from langgraph.graph import StateGraph; print('✓ All imports work')"
```

### **5. Run the Application**
```bash
# Using run.sh
./run.sh

# Or manually  
python src/main/app/main.py
```

---

## 🚀 Quick Start (Complete)

```bash
cd helix
./setup.sh                    # One-time setup
source .venv/bin/activate     # Activate venv
./run.sh                      # Start application
```

---

## ⚠️ Important Notes

### **Virtual Environment**
- **helix/** has its OWN `.venv`
- Do NOT use the parent `.venv` from Langgraph/
- Always run from `helix/` directory
- Always activate `helix/.venv`

### **Python Version**
- Requires Python 3.11 or higher
- Check with: `python3 --version`

### **Dependencies**
- All installed via `setup.sh`
- Or manually: `pip3 install -r requirements.txt`

---

## 📊 Directory Structure

```
Langgraph/
├── helix/                  ← Work here
│   ├── .venv/             ← helix's own venv
│   ├── src/main/app/
│   │   └── main.py        ← Entry point
│   ├── setup.sh           ← Run this first
│   ├── run.sh             ← Run this to start
│   └── requirements.txt
│
└── test/                   ← Reference only
```

---

## 🧪 Testing

### **Test Middleware Mode**:
```bash
cd helix
source .venv/bin/activate
APP_MODE=middleware SERIES_ID=product_b_weekly python src/main/app/main.py
```

### **Test Microservice Mode**:
```bash
cd helix
source .venv/bin/activate
APP_MODE=microservice python src/main/app/main.py
```

Server will start at http://localhost:8080

---

## 🔧 Troubleshooting

### **"No module named 'langgraph'"**
```bash
cd helix
./setup.sh  # Re-run setup
```

### **"Virtual environment not found"**
```bash
cd helix
python3 -m venv .venv
source .venv/bin/activate
pip3 install -r requirements.txt
```

### **Import errors**
Make sure you're running from `helix/` directory:
```bash
pwd  # Should show: .../Langgraph/helix
```

---

## ✅ Verification

After setup, verify everything works:

```bash
cd helix
source .venv/bin/activate

# Check Python
python3 --version

# Check langgraph
python3 -c "import langgraph; print('✓ langgraph installed')"

# Check app structure
python3 -c "from src.main.app.config import get_settings; print('✓ imports work')"

# Run application
./run.sh
```

---

## 📝 Summary

**Setup Required**:
1. `cd helix`
2. `./setup.sh`
3. `source .venv/bin/activate`
4. `./run.sh`

**Always work from helix/ directory!**

---

**Once setup is complete, the application will run successfully.** 🚀
