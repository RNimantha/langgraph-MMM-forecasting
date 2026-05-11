#!/usr/bin/env python3
"""Fix langgraph folder name imports."""
import re
from pathlib import Path

# Update langgraph folder references
REPLACEMENTS = [
    (r'from src\.main\.app\.langgraph\.', 'from src.main.app.graphs_orchestration.'),
    (r'import src\.main\.app\.langgraph\.', 'import src.main.app.graphs_orchestration.'),
]

def fix_file(file_path: Path) -> int:
    try:
        content = file_path.read_text()
        original = content
        count = 0
        
        for pattern, replacement in REPLACEMENTS:
            content, n = re.subn(pattern, replacement, content)
            count += n
        
        if content != original:
            file_path.write_text(content)
            return count
        return 0
    except Exception as e:
        print(f"Error: {e}")
        return 0

app_dir = Path("src/main/app")
total = 0
for py_file in app_dir.rglob("*.py"):
    count = fix_file(py_file)
    if count > 0:
        print(f"✓ {py_file}: {count} changes")
        total += count

print(f"\n✅ Total: {total} imports fixed")
