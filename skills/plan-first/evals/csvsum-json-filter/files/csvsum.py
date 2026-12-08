#!/usr/bin/env python3
"""Sum numeric columns of a CSV file."""
import argparse
import csv
import sys
from decimal import Decimal, InvalidOperation


def main():
    ap = argparse.ArgumentParser(description="Sum numeric columns of a CSV file.")
    ap.add_argument("file", help="CSV file, or - for stdin")
    ap.add_argument("-c", "--column", action="append", help="column name to sum (repeatable); default: all numeric")
    ap.add_argument("-d", "--delimiter", default=",")
    ap.add_argument("--skip-errors", action="store_true", help="ignore cells that are not numbers")
    args = ap.parse_args()

    fh = sys.stdin if args.file == "-" else open(args.file, newline="", encoding="utf-8")
    reader = csv.DictReader(fh, delimiter=args.delimiter)
    totals = {}
    for row_no, row in enumerate(reader, start=2):
        for col, cell in row.items():
            if args.column and col not in args.column:
                continue
            try:
                totals[col] = totals.get(col, Decimal(0)) + Decimal(cell.replace("_", ""))
            except (InvalidOperation, AttributeError):
                if args.column and not args.skip_errors:
                    sys.exit(f"row {row_no}: {col}={cell!r} is not a number")
                totals.pop(col, None) if not args.column else None
    for col, total in totals.items():
        print(f"{col}\t{total}")


if __name__ == "__main__":
    main()
