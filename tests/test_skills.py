"""Run the same checks that ship with the mother skill."""
from pathlib import Path
import unittest


def load_tests(loader, tests, pattern):
    folder=Path(__file__).resolve().parents[1]/'skills/personal-consultant/tests'
    return unittest.TestLoader().discover(str(folder),pattern='test_*.py')
