#!/usr/bin/env python3
"""Script to update all import paths to new structure."""
import re
from pathlib import Path


# Import mapping rules
IMPORT_REPLACEMENTS = [
    # app.graphs -> src.main.app.langgraph.nodes
    (r'from app\.graphs\.', 'from src.main.app.langgraph.nodes.'),
    (r'import app\.graphs\.', 'import src.main.app.langgraph.nodes.'),
    
    # app.tools -> src.main.app.langgraph.tools
    (r'from app\.tools\.', 'from src.main.app.langgraph.tools.'),
    (r'import app\.tools\.', 'import src.main.app.langgraph.tools.'),
    
    # app.ml_model -> src.main.app.models.ml_model
    (r'from app\.ml_model\.', 'from src.main.app.models.ml_model.'),
    (r'import app\.ml_model\.', 'import src.main.app.models.ml_model.'),
    
    # app.schema -> src.main.app.models.schema  
    (r'from app\.schema\.', 'from src.main.app.models.schema.'),
    (r'import app\.schema\.', 'import src.main.app.models.schema.'),
    
    # app.service -> src.main.app.service
    (r'from app\.service\.', 'from src.main.app.service.'),
    (r'import app\.service\.', 'import src.main.app.service.'),
    
    # app.controller -> src.main.app.controller
    (r'from app\.controller\.', 'from src.main.app.controller.'),
    (r'import app\.controller\.', 'import src.main.app.controller.'),
    
    # app.api -> src.main.app.controller.api
    (r'from app\.api\.', 'from src.main.app.controller.api.'),
    (r'import app\.api\.', 'import src.main.app.controller.api.'),
    
    # app.util -> src.main.app.utils
    (r'from app\.util\.', 'from src.main.app.utils.'),
    (r'import app\.util\.', 'import src.main.app.utils.'),
    
    # app.data -> src.main.app.dao.data
    (r'from app\.data\.', 'from src.main.app.dao.data.'),
    (r'import app\.data\.', 'import src.main.app.dao.data.'),
    
    # MM_model (old) -> src.main.app.models.ml_model
    (r'from MM_model\.', 'from src.main.app.models.ml_model.'),
    (r'import MM_model\.', 'import src.main.app.models.ml_model.'),
]


def update_file_imports(file_path: Path) -> int:
    """Update imports in a single file.
    
    Returns:
        Number of replacements made
    """
    try:
        content = file_path.read_text()
        original_content = content
        replacements = 0
        
        for pattern, replacement in IMPORT_REPLACEMENTS:
            content, count = re.subn(pattern, replacement, content)
            replacements += count
        
        if content != original_content:
            file_path.write_text(content)
            return replacements
        
        return 0
        
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return 0


def main():
    """Update all Python files in helix/src/main/app/."""
    app_dir = Path("helix/src/main/app")
    
    if not app_dir.exists():
        print(f"Error: {app_dir} does not exist")
        return
    
    total_files = 0
    total_replacements = 0
    
    # Find all Python files
    for py_file in app_dir.rglob("*.py"):
        replacements = update_file_imports(py_file)
        if replacements > 0:
            total_files += 1
            total_replacements += replacements
            print(f"✓ {py_file.relative_to('helix')}: {replacements} imports updated")
    
    print(f"\n✅ Updated {total_files} files with {total_replacements} import changes")


if __name__ == "__main__":
    main()
