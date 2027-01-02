#!/usr/bin/env bash
# Run a pipeline script, a notebook or a make command, and save everything it prints to output.txt
# (replaced on each run).
# Usage:  ./run.sh pipeline/fetch_ots.py
#         ./run.sh pipeline/build_charts.py top_supplier_share_3_years   (anything after the script is passed to it)
#         ./run.sh notebooks/raw_trade_data.ipynb
#         ./run.sh build                                            (any command in the Makefile)
set -o pipefail

case "$1" in
  *.py)
    python "$@" 2>&1 | tee output.txt
    ;;
  *.ipynb)
    # 1. Execute the whole notebook in a fresh kernel, into a temporary copy (the .ipynb on disk is not changed).
    #    --allow-errors keeps going past a failing cell, so the error appears in the output.
    # 2. Print each cell's code and plain-text output, so tables show as aligned text rather than HTML.
    tmp_dir=$(mktemp -d)
    {
      jupyter nbconvert --to notebook --execute --allow-errors --ExecutePreprocessor.timeout=1800 \
        --output-dir "$tmp_dir" --output executed "$1" &&
      python tools/nb_to_text.py "$tmp_dir/executed.ipynb"
    } 2>&1 | tee output.txt
    rm -rf "$tmp_dir"
    ;;
  *)
    # Anything else is a make command, and ./run.sh on its own lists them
    make "$@" 2>&1 | tee output.txt
    ;;
esac
