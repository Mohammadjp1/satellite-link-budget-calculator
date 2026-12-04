"""Worked example scenarios for the link budget calculator.

Both scenarios use realistic parameters of the kind a teleport engineer
would put into a first-pass budget. They are clear-sky, single-carrier
budgets; a production budget would add rain fade, pointing, polarisation
and intermodulation allowances on top.
"""

from __future__ import annotations

from link_budget import (antenna_gain_dbi, compute_link_budget, eirp_dbw,
                         power_watts_to_dbw)


def ku_band_geo_downlink() -> dict:
    """Ku-band GEO downlink: satellite -> 0.9 m receive dish.

    A DVB-S2 carrier in a 36 MHz transponder. The satellite EIRP is taken
    as given (that is how operators publish it); the receive G/T is built
    up from the dish and LNB hardware.
    """
    params = dict(
        eirp_dbw_value=50.0,            # satellite EIRP toward the terminal
        frequency_ghz=12.0,             # Ku downlink band (11.7-12.2 GHz)
        distance_km=38_000.0,           # GEO slant range at ~30 deg elevation
        rx_dish_diameter_m=0.9,
        rx_efficiency=0.65,
        antenna_temp_k=35.0,            # sky + spillover at Ku, clear sky
        receiver_noise_figure_db=0.8,   # typical Ku LNB
        feed_loss_db=0.0,
        other_losses_db=1.0,            # atmosphere + pointing allowance
        noise_bandwidth_hz=36e6,        # 36 MHz transponder
        bit_rate_bps=45e6,              # information rate in the carrier
        required_eb_n0_db=8.0,          # DVB-S2 8PSK-class threshold + impl.
    )
    return {
        "title": "Ku-band GEO DOWNLINK (satellite -> 0.9 m dish)",
        "params": params,
        "result": compute_link_budget(**params),
    }


def c_band_geo_uplink() -> dict:
    """C-band GEO uplink: 7.3 m teleport dish -> satellite.

    Here the earth-station EIRP is built up from the HPA power and the
    uplink dish gain, and the satellite is characterised by its published
    G/T (typical of a C-band global beam).
    """
    tx_power_dbw = power_watts_to_dbw(200.0)          # 200 W HPA
    tx_gain = antenna_gain_dbi(7.3, 6.0, efficiency=0.65)
    eirp = eirp_dbw(tx_power_dbw, tx_gain, losses_db=1.0)  # feed/misc loss

    params = dict(
        eirp_dbw_value=eirp,
        frequency_ghz=6.0,              # C uplink band (5.925-6.425 GHz)
        distance_km=38_000.0,           # GEO slant range
        g_over_t_db_per_k=-2.0,         # satellite G/T, global beam (given)
        other_losses_db=0.5,            # atmosphere + pointing allowance
        noise_bandwidth_hz=36e6,        # 36 MHz transponder
        bit_rate_bps=30e6,
        required_eb_n0_db=6.5,          # QPSK-class threshold + impl.
    )
    return {
        "title": "C-band GEO UPLINK (7.3 m teleport dish -> satellite)",
        "transmit_chain": [
            ("HPA output power", tx_power_dbw, "dBW (200 W)"),
            ("Uplink antenna gain (7.3 m @ 6 GHz)", tx_gain, "dBi"),
            ("Feed / misc losses", 1.0, "dB"),
            ("Earth-station EIRP", eirp, "dBW"),
        ],
        "params": params,
        "result": compute_link_budget(**params),
    }


SCENARIOS = {
    "ku-downlink": ku_band_geo_downlink,
    "c-uplink": c_band_geo_uplink,
}
