# Makes `labs_common` importable from every lab when pytest is run from course/ or any lab dir.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
