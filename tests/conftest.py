# TPO-3/tests/conftest.py

import os
import sys

# Путь до корня проекта: .../TPO-3
PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))

# Путь до src: .../TPO-3/src
SRC_DIR = os.path.join(PROJECT_ROOT, "src")

# Добавляем src в sys.path, если его там ещё нет
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)
