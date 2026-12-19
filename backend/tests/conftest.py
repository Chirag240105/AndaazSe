import os
import sys

# Make `shared` importable the same way it is inside a Lambda.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
