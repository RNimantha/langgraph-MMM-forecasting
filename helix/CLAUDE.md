# Helix Forecasting - Development Guidelines

## Project Overview

Helix Forecasting is a production-grade forecasting and Marketing Mix Modeling (MMM) platform built with LangGraph orchestration. The application uses a multi-graph architecture for deterministic, reproducible ML/DS operations.

---

## Architecture Principles

### 1. **Graph-Based Orchestration**
- Use LangGraph for all workflow orchestration
- Each major operation (forecast, MMM, training, visualization) has its own graph
- Graphs can invoke sub-graphs for complex operations

### 2. **Deterministic Execution**
- All forecast/MMM values come from mathematical models
- LLM only routes requests and generates summaries
- No hallucinated numbers in results

### 3. **Separation of Concerns**
- **Nodes**: Graph node implementations (`langgraph/nodes/`)
- **Tools**: Reusable tools (`langgraph/tools/`)
- **Services**: Business logic (`service/`)
- **DAOs**: Data access (`dao/`)
- **Models**: Domain models and ML models (`models/`)

### 4. **Immutable State**
- All graph states are Pydantic models
- Use `.model_copy(update={...})` for state updates
- Never mutate state in-place

---

## Project Structure

```
helix/
├── src/main/app/              
│   ├── auth/                  # Authentication & authorization
│   ├── config/                # Configuration management  
│   ├── controller/            # REST API controllers
│   │   └── api/              # Additional API routes
│   ├── dao/                   # Data access layer
│   │   └── data/             # Data files and loaders
│   ├── models/                # Domain models & ML models
│   │   ├── ml_model/         # MMM models (Meridian/Robyn)
│   │   └── schema/           # Pydantic schemas (if needed)
│   ├── service/               # Business logic
│   │   └── adapters/         # Model adapters
│   ├── langgraph/             # LangGraph implementation
│   │   ├── nodes/            # Graph nodes (chat, ML/DS, viz, training)
│   │   └── tools/            # Tools and contracts
│   ├── utils/                 # Shared utilities
│   └── main.py               # Application entrypoint
├── src/main/resources/        # Configuration files
│   ├── dev/                  # Development config
│   ├── qa/                   # QA config
│   └── prod/                 # Production config
├── requirements.txt           
├── run.sh                     # Startup script
├── CLAUDE.md                  # This file
└── README.md                  
```

---

## Coding Standards

### **Import Organization**

```python
# Standard library imports
from __future__ import annotations
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

# Third-party imports
from pydantic import BaseModel, Field
from langgraph.graph import END, StateGraph

# Local imports
from src.main.app.utils.utils import get_logger
from src.main.app.service.forecast_service_v1 import get_forecast_service
```

### **Naming Conventions**

- **Modules**: `snake_case` (e.g., `chat_graph.py`)
- **Classes**: `PascalCase` (e.g., `ChatGraphState`)
- **Functions**: `snake_case` (e.g., `run_chat_graph`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `APP_MODE`)
- **Private functions**: `_snake_case` (e.g., `_load_data`)

### **Graph Nodes**

```python
def node_name(state: GraphState) -> GraphState:
    """Node description.
    
    Args:
        state: Current graph state
        
    Returns:
        Updated graph state
    """
    logger.info("Node executing...")
    
    try:
        # Node logic
        result = do_something()
        
        return state.model_copy(update={
            "field": result,
            "debug": {**state.debug, "node_complete": "true"}
        })
        
    except Exception as e:
        logger.exception("Node failed")
        errors = state.errors + [f"Error: {str(e)}"]
        return state.model_copy(update={"errors": errors})
```

### **Error Handling**

Always handle errors gracefully:
- Use try/except in all nodes
- Accumulate errors in state
- Log with context
- Provide fallback behavior

### **Logging**

```python
from src.main.app.utils.utils import get_logger

logger = get_logger("module_name")

logger.info("Operation starting...")
logger.warning("Potential issue detected")
logger.error("Operation failed")
logger.exception("Exception occurred")  # Includes stack trace
```

---

## Graph Development

### **Creating a New Graph**

1. **Define State Model** in `langgraph/nodes/state_models.py`:
```python
class MyGraphState(BaseModel):
    input_data: str
    output_data: Optional[str] = None
    errors: List[str] = Field(default_factory=list)
    debug: Dict[str, Any] = Field(default_factory=dict)
```

2. **Create Graph File** in `langgraph/nodes/my_graph.py`:
```python
from langgraph.graph import END, StateGraph

def my_node(state: MyGraphState) -> MyGraphState:
    # Node implementation
    return state.model_copy(update={...})

def build_my_graph():
    workflow = StateGraph(MyGraphState)
    workflow.add_node("my_node", my_node)
    workflow.set_entry_point("my_node")
    workflow.add_edge("my_node", END)
    return workflow.compile()
```

3. **Add to Main Graph** if needed:
```python
def trigger_my_graph(state: ChatGraphState) -> ChatGraphState:
    result = run_my_graph(...)
    return state.model_copy(update={"my_result": result})
```

### **Creating a New Tool**

Place in `langgraph/tools/` and follow contract patterns:

```python
from pydantic import BaseModel

class ToolRequest(BaseModel):
    """Tool input schema."""
    param1: str
    param2: int

class ToolResult(BaseModel):
    """Tool output schema."""
    result: Any
    metadata: Dict

def my_tool(request: ToolRequest) -> ToolResult:
    """Tool implementation."""
    # Tool logic
    return ToolResult(result=..., metadata={})
```

---

## Testing Guidelines

### **Unit Tests**
- Test individual graph nodes
- Test adapters in isolation
- Mock external dependencies

### **Integration Tests**
- Test complete graph execution
- Test API endpoints
- Test middleware mode

### **Test Files Location**
- Keep tests near code or in separate `tests/` directory
- Follow naming: `test_*.py`

---

## Running the Application

### **Development**
```bash
./run.sh
# or
APP_ENV=dev APP_MODE=microservice ./run.sh
```

### **QA**
```bash
APP_ENV=qa ./run.sh
```

### **Production**
```bash
APP_ENV=prod APP_MODE=microservice ./run.sh
```

### **Middleware Mode**
```bash
APP_MODE=middleware SERIES_ID=product_b_weekly ./run.sh
```

---

## Configuration Management

### **Environment-Based**
- `dev`: Local development
- `qa`: QA/staging environment
- `prod`: Production environment

### **Config Files**
Located in `src/main/resources/{env}/config.json`

### **Environment Variables Override**
Environment variables take precedence over config files.

---

## Adding New Features

### **New Model Adapter**
1. Create in `service/adapters/my_adapter.py`
2. Extend `ForecastAdapter` base class
3. Implement `fit()` and `predict()` methods
4. Register in `model_registry.py`

### **New API Endpoint**
1. Add to appropriate controller
2. Define request/response models
3. Call graph or service layer
4. Handle errors gracefully

### **New Graph Node**
1. Define in appropriate graph file
2. Follow state update pattern
3. Add error handling
4. Add logging
5. Update graph builder to include node

---

## Debugging

### **Enable Debug Logging**
```bash
export LOG_LEVEL=DEBUG
./run.sh
```

### **Check Graph Execution**
Look for `AUDIT` log lines:
```
[INFO] chat_graph - AUDIT: route=forecast_baseline, errors=0, latency_ms=35
```

### **Inspect Artifacts**
```bash
ls -la artifacts/meridian/
cat artifacts/meridian/{artifact_id}/meta.json
```

### **View Middleware Output**
```bash
cat runs/{timestamp}.json | jq
```

---

## Performance Considerations

### **Caching**
- L1 (memory): <1ms access
- L2 (Redis): Persistent, ~5ms access
- Cache keys include data hash for invalidation

### **Async Operations**
- Currently synchronous
- Can add async/await for I/O operations
- Consider async graph execution for long-running tasks

### **Graph Optimization**
- Keep nodes focused and small
- Avoid heavy computation in nodes
- Delegate to services for complex logic

---

## Security Notes

### **Authentication** (TODO)
- Implement in `auth/auth_service.py`
- Add middleware to FastAPI
- Validate tokens on protected endpoints

### **Input Validation**
- Always use Pydantic models
- Validate file paths
- Sanitize user inputs

### **Rate Limiting** (TODO)
- Add to prevent API abuse
- Configure per-endpoint limits

---

## Deployment

### **Docker** (Recommended)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY helix/ /app/
CMD ["python", "src/main/app/main.py"]
```

### **Environment Variables**
Set in deployment platform:
- `APP_MODE=microservice`
- `APP_ENV=prod`
- `REDIS_HOST=...`
- `PORT=8080`

---

## Common Patterns

### **Service Pattern**
```python
class MyService:
    def __init__(self):
        self._cache = {}
    
    def do_something(self, input: str) -> str:
        # Service logic
        return result

# Singleton pattern
_service_instance = None

def get_my_service() -> MyService:
    global _service_instance
    if _service_instance is None:
        _service_instance = MyService()
    return _service_instance
```

### **DAO Pattern**
```python
class MyDAO:
    def load_data(self, id: str) -> Data:
        # Data access logic
        return data
    
    def save_data(self, data: Data) -> str:
        # Save logic
        return id
```

---

## Troubleshooting

### **Import Errors**
- Check `sys.path` includes helix root
- Verify `__init__.py` files exist
- Use absolute imports from `src.main.app`

### **Redis Connection Failed**
- Not critical - L1 cache still works
- Check Redis is running: `redis-cli ping`

### **Module Not Found**
- Activate virtual environment
- Install dependencies: `pip install -r requirements.txt`

---

## Additional Resources

- **README.md** - Project overview and quick start
- **MD/** - Detailed documentation
- **src/main/resources/** - Configuration examples

---

**Version**: 2.0.0  
**Last Updated**: 2026-01-19  
**Architecture**: Multi-Graph with LangGraph
