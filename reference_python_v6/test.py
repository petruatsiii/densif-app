"""Lance toute la série de tests du v6 : python test.py   (options pytest acceptées, ex. python test.py -k numerique)."""
import sys

import pytest

if __name__ == "__main__":
    sys.exit(pytest.main(["-q", "tests", *sys.argv[1:]]))
