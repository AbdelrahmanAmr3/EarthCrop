"""Command line entry point."""
import argparse
import csv
import sys

from . import __version__
from .thermal import season


def main(argv=None):
    parser = argparse.ArgumentParser(prog="earthcrop", description="Tools for crop simulations.")
    parser.add_argument("--version", action="version", version=f"earthcrop {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    gdd = commands.add_parser("gdd", help="growing degree days from a daily weather CSV")
    gdd.add_argument("weather", help="CSV with the columns date, tmin_c and tmax_c")
    gdd.add_argument("--base", type=float, default=8.0, help="base temperature in °C (default: 8)")
    gdd.add_argument("--upper", type=float, help="upper temperature limit in °C")
    args = parser.parse_args(argv)
    try:
        with open(args.weather, encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        totals = season([(float(r["tmin_c"]), float(r["tmax_c"])) for r in rows], args.base, args.upper)
        dates = [r["date"] for r in rows]
    except KeyError as exc:
        parser.error(f"The CSV has no {exc.args[0]} column.")
    except (OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["date", "gdd_total"])
    writer.writerows((day, f"{total:.1f}") for day, total in zip(dates, totals))
    return 0
