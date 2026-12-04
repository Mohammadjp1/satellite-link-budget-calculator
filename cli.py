#!/usr/bin/env python3
"""Command-line interface for the satellite link budget calculator.

Usage:
    python3 cli.py                        # Ku-band GEO downlink (default)
    python3 cli.py --scenario c-uplink    # C-band GEO uplink
    python3 cli.py --eirp-dbw 48 --dish-m 1.2 --data-rate-mbps 30
                                          # downlink with your own numbers

Any parameter of the downlink scenario can be overridden from the command
line; run with --help for the full list.
"""

from __future__ import annotations

import argparse
import sys

from examples import SCENARIOS, ku_band_geo_downlink
from link_budget import compute_link_budget


def print_budget(title: str, result, transmit_chain=None) -> None:
    """Print a step-by-step budget table."""
    print("=" * 68)
    print(f"  {title}")
    print("=" * 68)
    if transmit_chain:
        for label, value, unit in transmit_chain:
            print(f"  {label:<42} {value:>9.2f}  {unit}")
        print("-" * 68)
    for label, value, unit in result.steps:
        print(f"  {label:<42} {value:>9.2f}  {unit}")
    print("-" * 68)
    verdict = "LINK CLOSES" if result.margin_db >= 0 else "LINK DOES NOT CLOSE"
    print(f"  Verdict: {verdict} "
          f"(margin {result.margin_db:+.2f} dB over required Eb/N0)")
    print()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Satellite link budget calculator (GEO, single carrier)")
    p.add_argument("--scenario", choices=sorted(SCENARIOS),
                   default="ku-downlink",
                   help="worked example to run (default: ku-downlink)")

    g = p.add_argument_group(
        "downlink overrides (applied to the ku-downlink scenario)")
    g.add_argument("--eirp-dbw", type=float,
                   help="satellite EIRP in dBW")
    g.add_argument("--frequency-ghz", type=float,
                   help="carrier frequency in GHz")
    g.add_argument("--distance-km", type=float,
                   help="slant range in km")
    g.add_argument("--dish-m", type=float,
                   help="receive dish diameter in metres")
    g.add_argument("--efficiency", type=float,
                   help="receive antenna efficiency, 0-1")
    g.add_argument("--antenna-temp-k", type=float,
                   help="antenna noise temperature in kelvin")
    g.add_argument("--noise-figure-db", type=float,
                   help="receiver (LNB) noise figure in dB")
    g.add_argument("--feed-loss-db", type=float,
                   help="feed loss in dB")
    g.add_argument("--other-losses-db", type=float,
                   help="atmospheric / pointing losses in dB")
    g.add_argument("--bandwidth-mhz", type=float,
                   help="noise bandwidth in MHz")
    g.add_argument("--data-rate-mbps", type=float,
                   help="information bit rate in Mbit/s")
    g.add_argument("--required-ebn0-db", type=float,
                   help="required Eb/N0 in dB")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    overrides = {k: v for k, v in vars(args).items()
                 if k != "scenario" and v is not None}

    if args.scenario == "ku-downlink" and overrides:
        base = ku_band_geo_downlink()
        params = dict(base["params"])
        key_map = {
            "eirp_dbw": "eirp_dbw_value",
            "frequency_ghz": "frequency_ghz",
            "distance_km": "distance_km",
            "dish_m": "rx_dish_diameter_m",
            "efficiency": "rx_efficiency",
            "antenna_temp_k": "antenna_temp_k",
            "noise_figure_db": "receiver_noise_figure_db",
            "feed_loss_db": "feed_loss_db",
            "other_losses_db": "other_losses_db",
            "bandwidth_mhz": "noise_bandwidth_hz",
            "data_rate_mbps": "bit_rate_bps",
            "required_ebn0_db": "required_eb_n0_db",
        }
        for cli_name, value in overrides.items():
            param_name = key_map[cli_name]
            if cli_name == "bandwidth_mhz":
                value = value * 1e6
            elif cli_name == "data_rate_mbps":
                value = value * 1e6
            params[param_name] = value
        title = "Ku-band GEO DOWNLINK  [custom parameters]"
        print_budget(title, compute_link_budget(**params))
        return 0

    if overrides:
        print("error: parameter overrides only apply to the ku-downlink "
              "scenario", file=sys.stderr)
        return 2

    scenario = SCENARIOS[args.scenario]()
    print_budget(scenario["title"], scenario["result"],
                 scenario.get("transmit_chain"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
