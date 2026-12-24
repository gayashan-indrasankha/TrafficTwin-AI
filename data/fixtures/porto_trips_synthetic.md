# Porto trip fixture for TT-060

These rows are **synthetic**, invented solely to test the UCI CSV shape and
subset boundaries. They are not observations, real taxi trips, or a source for
training and evaluation. The first trip starts at the inclusive UTC boundary,
the second at the exclusive boundary, and the third has `MISSING_DATA=True`.

The real source archive and selected trips remain under `TT_DATA_DIR` outside
the repository. No real GPS trajectory or taxi identifier is committed.
