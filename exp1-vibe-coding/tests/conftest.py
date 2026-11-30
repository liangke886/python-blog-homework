import sys
from pathlib import Path

# 让 tests 目录可以直接 import src 包
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
