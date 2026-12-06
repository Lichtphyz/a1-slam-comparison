#!/usr/bin/env bash
# Build the report PDF (main.pdf) from this folder. Needs TeX Live with the IEEEtran class
# (Ubuntu: texlive-latex-extra texlive-publishers texlive-science).
set -euo pipefail
cd "$(dirname "$0")"
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
