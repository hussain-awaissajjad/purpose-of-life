"""Build data/library/quran.json from the Tanzil file in data/raw/.

Usage:  python scripts/import_tanzil.py
"""

from pol.library.tanzil import main

if __name__ == "__main__":
    main()
