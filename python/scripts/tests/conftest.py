"""Add scripts/ and ai_service/ to Python path for tests."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
