# LangGraph Forecasting and MMM PoC

This repository contains a graph-based forecasting and marketing mix modeling proof-of-concept with an enterprise-style project structure.

---

## 📁 Repository Structure

```
Langgraph/
├── helix/                    # ⭐ Main application (enterprise structure)
│   ├── src/main/app/         # Application code
│   │   ├── main.py          # Entry point
│   │   ├── auth/            # Authentication
│   │   ├── config/          # Configuration
│   │   ├── controller/      # REST API
│   │   ├── dao/             # Data access
│   │   ├── models/          # Domain & ML models
│   │   ├── service/         # Business logic
│   │   ├── graphs_orchestration/  # LangGraph orchestration
│   │   │   ├── nodes/      # Graph implementations
│   │   │   └── tools/      # Tools & contracts
│   │   └── utils/          # Utilities
│   ├── run.sh              # Startup script
│   ├── requirements.txt
│   ├── CLAUDE.md           # Dev guidelines
│   └── README.md           # Project docs
│
└── test/                    # Old/legacy code for reference
    ├── app/                # Original app structure
    ├── MD/                 # Documentation
    ├── scripts/            # Utility scripts
    └── ...
```

---

## 🚀 Quick Start

### **Navigate to the main app directory**:
```bash
cd helix
```

### **Install & Run**:
```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip3 install -r requirements.txt

# Run the application
./run.sh
```

Server starts at http://localhost:8080

---

## 📊 What's in Each Folder

### **Main Application (`helix/`)**
The primary application code includes:
- ✅ Multi-graph architecture (Chat, ML/DS, Viz, Training)
- ✅ Training support (via API and middleware)
- ✅ MMM integration (Marketing Mix Modeling)
- ✅ Environment-based configuration
- ✅ Clean layer separation

**Use this directory for development.**

### **test/** - Legacy/Reference
Contains the original code structure for reference:
- Original `app/` folder
- Documentation in `MD/`
- Old scripts and utilities
- Previous implementations

**For reference only - do not use for development**

---

## 🎯 Running the Application

All commands should be run from the main app directory:

```bash
cd helix

# Microservice mode (API server)
APP_MODE=microservice ./run.sh

# Middleware mode (batch processing)
APP_MODE=middleware SERIES_ID=product_b_weekly ./run.sh

# Training
APP_MODE=middleware TRAIN_MODEL=meridian TRAIN_SERIES_ID=product_b_weekly TRAIN_FREQUENCY=W ./run.sh
```

---

## 📚 Documentation

- **helix/README.md** - Detailed application documentation
- **helix/CLAUDE.md** - Development guidelines
- **helix/MIGRATION_GUIDE.md** - Migration details
- **test/MD/** - Legacy documentation

---

## 🔧 Development

### **Main entry point**: 
```
helix/src/main/app/main.py
```

### **API controllers**: 
```
helix/src/main/app/controller/
```

### **LangGraph nodes**: 
```
helix/src/main/app/graphs_orchestration/nodes/
```

See **helix/CLAUDE.md** for development guidelines.

---

## ✨ Summary

- **helix/** = Main application code
- **test/** = Legacy code (reference only)

**Start here**: `cd helix && ./run.sh` 🚀
