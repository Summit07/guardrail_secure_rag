"""
Backend package for Secure RAG with Guardrails Evaluation System.
"""
import sys
from pathlib import Path

# Ensure backend directory is in sys.path so submodules can be imported directly
BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent

for path_dir in (str(BACKEND_DIR), str(ROOT_DIR)):
    if path_dir not in sys.path:
        sys.path.insert(0, path_dir)
