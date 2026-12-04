# Companion code for *AI-Powered Operations Research*

Code, data, prompts, checkers and tests for the book *AI-Powered
Operations Research: Integrating Artificial Intelligence into Your
Mathematical Optimization Workflow* by Mohammed Islam Hadjoudj.

Use the release tagged `v1.0` for the first edition. Known errors are
listed in `ERRATA.md`.

## Install

Tested on Linux with Python 3.13 and 3.12 and the lock file. Python
3.11 and earlier are not supported (PuLP 4 needs 3.12).

```bash
git clone https://github.com/OWNER/aior-book.git
cd aior-book/code
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements-lock.txt
pip install -e ".[dev]"
python ch01/listing_1_1.py         # the first listing of the book
cd ..
make check                         # ruff, mypy and the tests
```

Chapter 7 needs Ipopt and Couenne:
`pip install -e ".[nonlinear]"` then `idaes get-extensions --release 3.4.2`.
Chapter 17's app needs `pip install -e ".[app]"`.

## AI examples

Every assistant reply in the book is constructed and replayed from the
files in this repository; no live model run is reported. Nothing here
needs a language model or an API key. To send the prompts to a model of
your own, use the adapters in `aior/llm` (Chapter 2).

## Licence

The code is under the MIT License (`LICENSE`). The text of the book is
not part of this repository and is not covered by that licence.
