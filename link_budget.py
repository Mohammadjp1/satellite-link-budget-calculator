"""Satellite link budget calculations.

A link budget accounts for every gain and loss between a transmitter and a
receiver so an engineer can predict the carrier-to-noise performance of a
satellite link before it is built. This module implements the standard
closed-form equations used in teleport / ground-station engineering.

All functions are pure Python (standard library only). Logarithmic quantities
are in decibels (dB, dBW, dBi, dB/K, dB-Hz) as is conventional in RF work.

References (methodology):
    - G. Maral & M. Bousquet, "Satellite Communications Systems"
    - T. Pratt, C. Bostian & J. Allnutt, "Satellite Communications"
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

# --- Physical constants -----------------------------------------------------

SPEED_OF_LIGHT_M_S = 299_792_458.0          # m/s, exact (SI)
BOLTZMANN_CONSTANT = 1.380_649e-23          # J/K, exact (SI)

# 10*log10(k) in dB: -228.599 dBW/(K*Hz). Appears in every C/N0 calculation.
BOLTZMANN_DB = 10.0 * math.log10(BOLTZMANN_CONSTANT)

# Reference temperature for noise-figure definitions (ITU convention).
T0_KELVIN = 290.0


# --- Propagation ------------------------------------------------------------

def wavelength_m(frequency_ghz: float) -> float:
    """Free-space wavelength (m) for a carrier frequency given in GHz."""
    if frequency_ghz <= 0:
        raise ValueError("frequency must be positive")
    return SPEED_OF_LIGHT_M_S / (frequency_ghz * 1e9)


def free_space_path_loss_db(frequency_ghz: float, distance_km: float) -> float:
    """Free-space path loss (dB) between isotropic antennas.

        FSPL = 20*log10(4 * pi * d / lambda)

    Equivalent engineering form:
        FSPL(dB) = 92.45 + 20*log10(f_GHz) + 20*log10(d_km)
    """
    if distance_km <= 0:
        raise ValueError("distance must be positive")
    lam = wavelength_m(frequency_ghz)
    return 20.0 * math.log10(4.0 * math.pi * distance_km * 1e3 / lam)


# --- Antennas ---------------------------------------------------------------

def antenna_gain_dbi(diameter_m: float, frequency_ghz: float,
                     efficiency: float = 0.65) -> float:
    """Gain (dBi) of a parabolic reflector antenna.

        G = eta * (pi * D / lambda)^2

    Typical aperture efficiency eta is 0.55-0.75 for a well-made dish.
    """
    if diameter_m <= 0:
        raise ValueError("diameter must be positive")
    if not 0.0 < efficiency <= 1.0:
        raise ValueError("efficiency must be in (0, 1]")
    lam = wavelength_m(frequency_ghz)
    gain_linear = efficiency * (math.pi * diameter_m / lam) ** 2
    return 10.0 * math.log10(gain_linear)


def eirp_dbw(tx_power_dbw: float, tx_antenna_gain_dbi: float,
             losses_db: float = 0.0) -> float:
    """Effective Isotropic Radiated Power (dBW).

        EIRP = P_tx + G_tx - L_feed/misc
    """
    return tx_power_dbw + tx_antenna_gain_dbi - losses_db


def power_watts_to_dbw(watts: float) -> float:
    """Convert a power in watts to dBW."""
    if watts <= 0:
        raise ValueError("power must be positive")
    return 10.0 * math.log10(watts)


# --- Receiver noise ---------------------------------------------------------

def noise_temperature_from_noise_figure_db(noise_figure_db: float) -> float:
    """Equivalent input noise temperature (K) of a device with a given NF.

        T_e = T0 * (F - 1),  where F = 10^(NF/10) and T0 = 290 K.
    """
    f_linear = 10.0 ** (noise_figure_db / 10.0)
    return T0_KELVIN * (f_linear - 1.0)


def system_noise_temperature_k(antenna_temp_k: float,
                               receiver_noise_temp_k: float,
                               feed_loss_db: float = 0.0) -> float:
    """Total system noise temperature (K) referred to the antenna terminals.

    A lossy feed (waveguide run, etc.) at physical temperature T0 attenuates
    the sky noise and adds its own thermal noise:

        T_sys = T_ant / L + (1 - 1/L) * T0 + T_rx / L

    where L is the feed loss as a linear ratio. With no feed loss this
    reduces to the familiar T_sys = T_ant + T_rx.
    """
    if feed_loss_db < 0:
        raise ValueError("feed loss cannot be negative")
    loss_linear = 10.0 ** (feed_loss_db / 10.0)
    return (antenna_temp_k / loss_linear
            + (1.0 - 1.0 / loss_linear) * T0_KELVIN
            + receiver_noise_temp_k / loss_linear)


def figure_of_merit_db_per_k(rx_gain_dbi: float,
                             system_noise_temp_k: float) -> float:
    """Receive figure of merit G/T (dB/K).

        G/T = G_rx - 10*log10(T_sys)

    G/T is the single number that characterises a receiving earth station
    (or satellite receive payload): bigger is better.
    """
    if system_noise_temp_k <= 0:
        raise ValueError("system noise temperature must be positive")
    return rx_gain_dbi - 10.0 * math.log10(system_noise_temp_k)


# --- Carrier-to-noise --------------------------------------------------------

def carrier_to_noise_density_dbhz(eirp_dbw_value: float, path_loss_db: float,
                                  g_over_t_db_per_k: float,
                                  other_losses_db: float = 0.0) -> float:
    """Carrier-to-noise-density ratio C/N0 (dB-Hz).

        C/N0 = EIRP - L_path - L_other + G/T - 10*log10(k)
             = EIRP - L_path - L_other + G/T + 228.6
    """
    return (eirp_dbw_value - path_loss_db - other_losses_db
            + g_over_t_db_per_k - BOLTZMANN_DB)


def carrier_to_noise_db(c_n0_dbhz: float, noise_bandwidth_hz: float) -> float:
    """Carrier-to-noise ratio C/N (dB) in a given noise bandwidth.

        C/N = C/N0 - 10*log10(B)
    """
    if noise_bandwidth_hz <= 0:
        raise ValueError("bandwidth must be positive")
    return c_n0_dbhz - 10.0 * math.log10(noise_bandwidth_hz)


def eb_n0_from_c_n0_db(c_n0_dbhz: float, bit_rate_bps: float) -> float:
    """Energy-per-bit to noise-density ratio Eb/N0 (dB) from C/N0.

        Eb/N0 = C/N0 - 10*log10(R_b)
    """
    if bit_rate_bps <= 0:
        raise ValueError("bit rate must be positive")
    return c_n0_dbhz - 10.0 * math.log10(bit_rate_bps)


def eb_n0_from_c_n_db(c_n_db: float, noise_bandwidth_hz: float,
                      bit_rate_bps: float) -> float:
    """Eb/N0 (dB) from C/N measured in a known bandwidth.

        Eb/N0 = C/N + 10*log10(B / R_b)
    """
    if noise_bandwidth_hz <= 0 or bit_rate_bps <= 0:
        raise ValueError("bandwidth and bit rate must be positive")
    return c_n_db + 10.0 * math.log10(noise_bandwidth_hz / bit_rate_bps)


def link_margin_db(eb_n0_achieved_db: float, eb_n0_required_db: float) -> float:
    """Link margin (dB): how far the achieved Eb/N0 sits above the required
    Eb/N0 for the chosen modulation/coding at the target error rate.

    A positive margin means the link closes; operators typically design for
    2-5 dB of margin (more on rain-faded Ku/Ka-band downlinks) above the
    clear-sky requirement.
    """
    return eb_n0_achieved_db - eb_n0_required_db


# --- Whole-budget convenience ------------------------------------------------

@dataclass
class LinkBudgetResult:
    """Every intermediate step of a single-carrier link budget."""

    path_loss_db: float
    rx_gain_dbi: float | None          # None when G/T was supplied directly
    system_noise_temp_k: float | None  # None when G/T was supplied directly
    g_over_t_db_per_k: float
    c_n0_dbhz: float
    c_n_db: float
    eb_n0_db: float
    margin_db: float
    steps: list[tuple[str, float, str]] = field(default_factory=list)


def compute_link_budget(*, eirp_dbw_value: float, frequency_ghz: float,
                        distance_km: float,
                        noise_bandwidth_hz: float, bit_rate_bps: float,
                        required_eb_n0_db: float,
                        rx_dish_diameter_m: float | None = None,
                        rx_efficiency: float = 0.65,
                        antenna_temp_k: float | None = None,
                        receiver_noise_figure_db: float | None = None,
                        feed_loss_db: float = 0.0,
                        g_over_t_db_per_k: float | None = None,
                        other_losses_db: float = 0.0) -> LinkBudgetResult:
    """Run a complete single-carrier link budget.

    The receive side can be specified either as hardware (dish diameter +
    noise temperatures, from which G/T is derived) or directly as a G/T
    value, which is how satellite operators usually quote a payload.
    """
    fspl = free_space_path_loss_db(frequency_ghz, distance_km)
    steps: list[tuple[str, float, str]] = [
        ("Free-space path loss", fspl, "dB"),
    ]

    rx_gain = None
    t_sys = None
    if g_over_t_db_per_k is None:
        if rx_dish_diameter_m is None or antenna_temp_k is None \
                or receiver_noise_figure_db is None:
            raise ValueError(
                "specify either g_over_t_db_per_k or the receive hardware "
                "(rx_dish_diameter_m, antenna_temp_k, "
                "receiver_noise_figure_db)")
        rx_gain = antenna_gain_dbi(rx_dish_diameter_m, frequency_ghz,
                                   rx_efficiency)
        t_rx = noise_temperature_from_noise_figure_db(
            receiver_noise_figure_db)
        t_sys = system_noise_temperature_k(antenna_temp_k, t_rx, feed_loss_db)
        g_over_t = figure_of_merit_db_per_k(rx_gain, t_sys)
        steps += [
            ("Receive antenna gain", rx_gain, "dBi"),
            ("System noise temperature", t_sys, "K"),
            ("Figure of merit G/T", g_over_t, "dB/K"),
        ]
    else:
        g_over_t = g_over_t_db_per_k
        steps.append(("Figure of merit G/T (given)", g_over_t, "dB/K"))

    c_n0 = carrier_to_noise_density_dbhz(eirp_dbw_value, fspl, g_over_t,
                                         other_losses_db)
    c_n = carrier_to_noise_db(c_n0, noise_bandwidth_hz)
    eb_n0 = eb_n0_from_c_n0_db(c_n0, bit_rate_bps)
    margin = link_margin_db(eb_n0, required_eb_n0_db)
    steps += [
        ("Carrier-to-noise density C/N0", c_n0, "dB-Hz"),
        ("Carrier-to-noise ratio C/N", c_n, "dB"),
        ("Eb/N0 achieved", eb_n0, "dB"),
        ("Eb/N0 required", required_eb_n0_db, "dB"),
        ("Link margin", margin, "dB"),
    ]

    return LinkBudgetResult(
        path_loss_db=fspl, rx_gain_dbi=rx_gain,
        system_noise_temp_k=t_sys, g_over_t_db_per_k=g_over_t,
        c_n0_dbhz=c_n0, c_n_db=c_n, eb_n0_db=eb_n0, margin_db=margin,
        steps=steps)
