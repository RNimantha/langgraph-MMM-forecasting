# Migration Guide - Enterprise Structure

## ✅ Project Restructured to Enterprise Pattern

The project has been completely restructured to follow an enterprise-style organization pattern.

---

## 📁 Structure Comparison

### **Before (Original)**:
```
Langgraph/
├── app/
│   ├── main.py
│   ├── graphs/
│   ├── ml_model/
│   ├── service/
│   ├── util/
│   └── data/
├── main.py
└── requirements.txt
```

### **After (Enterprise)**:
```
helix/
├── src/main/app/
│   ├── main.py               # Single entry point
│   ├── auth/                 # Authentication
│   ├── config/               # Configuration
│   ├── controller/           # REST controllers
│   ├── dao/                  # Data access
│   ├── models/               # Domain & ML models
│   ├── service/              # Business logic
│   ├── langgraph/            # LangGraph orchestration
│   │   ├── nodes/           # Graph implementations
│   │   └── tools/           # Tool contracts
│   └── utils/                # Utilities
├── src/main/resources/       # Config files (dev/qa/prod)
├── run.sh                    # Startup script
├── CLAUDE.md                 # Dev guidelines
├── README.md                 # Documentation
└── requirements.txt
```

---

## 🔄 Folder Mapping

| Old Location | New Location |
|--------------|--------------|
| `app/graphs/` | `src/main/app/langgraph/nodes/` |
| `app/tools/` | `src/main/app/langgraph/tools/` |
| `app/ml_model/` | `src/main/app/models/ml_model/` |
| `app/schema/` | `src/main/app/models/schema/` |
| `app/service/` | `src/main/app/service/` |
| `app/controller/` | `src/main/app/controller/` |
| `app/util/` | `src/main/app/utils/` |
| `app/data/` | `src/main/app/dao/data/` |
| `app/api/` | `src/main/app/controller/api/` |
| `app/main.py` | `src/main/app/main.py` |
| `main.py` (root) | Deleted |

---

## 📝 Import Changes

All imports updated automatically (106 changes across 27 files):

### **Before**:
```python
from app.graphs.chat_graph import run_chat_graph
from app.service.forecast_service_v1 import get_forecast_service
from app.util.utils import get_logger
from app.ml_model.meridian_runner import run_meridian
```

### **After**:
```python
from src.main.app.langgraph.nodes.chat_graph import run_chat_graph
from src.main.app.service.forecast_service_v1 import get_forecast_service
from src.main.app.utils.utils import get_logger
from src.main.app.models.ml_model.meridian_runner import run_meridian
```

---

## 🚀 Setup Instructions

### **Step 1: Navigate to helix/**

```bash
cd helix
```

### **Step 2: Create Virtual Environment**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### **Step 3: Install Dependencies**

```bash
pip3 install -r requirements.txt
```

### **Step 4: Run the Application**

```bash
# Using run.sh (recommended)
./run.sh

# Or directly
APP_MODE=microservice python src/main/app/main.py
```

---

## 🔧 Using run.sh

The `run.sh` script handles:
- ✅ Virtual environment activation
- ✅ Environment variable setup
- ✅ Configuration loading
- ✅ Application startup

### **Examples**:

```bash
# Development (default)
./run.sh

# QA environment
APP_ENV=qa ./run.sh

# Production
APP_ENV=prod ./run.sh

# Middleware mode
APP_MODE=middleware SERIES_ID=product_b_weekly ./run.sh

# Training
APP_MODE=middleware TRAIN_MODEL=meridian TRAIN_SERIES_ID=product_b_weekly TRAIN_FREQUENCY=W ./run.sh
```

---

## 📊 New Features

### **1. Configuration Management** (`config/`)
- Environment-based configs (dev/qa/prod)
- Pydantic settings with validation
- Located in `src/main/resources/{env}/config.json`

### **2. Authentication Module** (`auth/`)
- Placeholder for JWT/API key auth
- Ready for implementation
- Service-based architecture

### **3. Data Access Layer** (`dao/`)
- Centralized data loading
- Abstraction over data sources
- Easy to extend for databases

### **4. Organized LangGraph** (`langgraph/`)
- **nodes/**: Graph implementations
- **tools/**: Tool contracts and implementations
- Clean separation

---

## 🎯 Key Changes

### **Graphs Renamed**:
- ✅ All graphs now in `langgraph/nodes/`
- ✅ Graph tools in `langgraph/tools/`
- ✅ State models centralized

### **Models Organized**:
- ✅ ML models in `models/ml_model/`
- ✅ Pydantic schemas in `models/schema/`
- ✅ Domain models separate from infrastructure

### **Single Entry Point**:
- ✅ All execution via `src/main/app/main.py`
- ✅ Mode switching via `APP_MODE` variable
- ✅ No multiple main files

---

## 🧪 Testing

```bash
cd helix

# Test structure
find src/main/app -name "*.py" | head -20

# Test imports
python3 -c "import sys; sys.path.insert(0, '.'); from src.main.app.config import get_settings; print('✓ Imports work')"

# Test application (after installing dependencies)
APP_MODE=middleware SERIES_ID=product_b_weekly ./run.sh
```

---

## 📚 Documentation

- **README.md** - Project overview and quick start
- **CLAUDE.md** - Development guidelines and patterns
- **MIGRATION_GUIDE.md** - This file
- **Original docs** - See parent `/MD` folder

---

## ⚙️ Configuration Files

### **Development** (`src/main/resources/dev/config.json`)
- Debug logging
- Hot reload enabled
- Local Redis

### **QA** (`src/main/resources/qa/config.json`)
- Info logging
- QA Redis instance
- Stub mode disabled

### **Production** (`src/main/resources/prod/config.json`)
- Warning logging only
- Production Redis with SSL
- Security enabled
- No hot reload

---

## 🎯 Benefits of New Structure

1. **✅ Enterprise-Ready**: Follows industry standards
2. **✅ Scalable**: Easy to add new modules
3. **✅ Organized**: Clear separation of concerns
4. **✅ Configurable**: Environment-based configs
5. **✅ Maintainable**: Logical folder structure
6. **✅ Testable**: Each layer independently testable

---

## 🚧 Next Steps

### **1. Install Dependencies in helix/**:
```bash
cd helix
python3 -m venv .venv
source .venv/bin/activate
pip3 install -r requirements.txt
```

### **2. Test the Application**:
```bash
./run.sh
```

### **3. Implement Real Meridian** (if needed):
```bash
pip3 install lightweight-mmm jax numpyro
```

Then update `MERIDIAN_STUB=false` in config

---

## 📝 Summary

The restructuring is **complete**!

**New root directory**: `helix/`  
**Main entry point**: `src/main/app/main.py`  
**Startup script**: `run.sh`  
**All imports**: Updated automatically (106 changes)  

**Status**: ✅ Ready to use after installing dependencies in helix/.venv

---

**Next**: `cd helix && ./run.sh` 🚀
