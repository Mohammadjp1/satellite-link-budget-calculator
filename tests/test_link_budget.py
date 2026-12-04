"""Unit tests for link_budget.

Expected values were calculated by hand from the standard textbook
formulas (Maral & Bousquet; Pratt, Bostian & Allnutt) independently of
this implementation, e.g.:

    FSPL(12 GHz, 38 000 km) = 32.45 + 20log10(12 000 MHz)
                            + 20log10(38 000 km) = 205.63 dB

Run with:  python3 -m unittest discover -s tests -v
"""

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from link_budget import (  # noqa: E402
    antenna_gain_dbi,
    carrier_to_noise_db,
    carrier_to_noise_density_dbhz,
    compute_link_budget,
    eb_n0_from_c_n0_db,
    eb_n0_from_c_n_db,
    eirp_dbw,
    figure_of_merit_db_per_k,
    free_space_path_loss_db,
    link_margin_db,
    noise_temperature_from_noise_figure_db,
    power_watts_to_dbw,
    system_noise_temperature_k,
)


class TestFreeSpacePathLoss(unittest.TestCase):
    def test_ku_geo_downlink(self):
        # Hand calc: 32.45 + 20log10(12000) + 20log10(38000) = 205.63 dB
        self.assertAlmostEqual(
            free_space_path_loss_db(12.0, 38_000.0), 205.63, delta=0.05)

    def test_c_band_uplink(self):
        # Hand calc: 32.45 + 20log10(6000) + 20log10(38000) = 199.61 dB
        self.assertAlmostEqual(
            free_space_path_loss_db(6.0, 38_000.0), 199.61, delta=0.05)

    def test_doubling_distance_adds_6db(self):
        near = free_space_path_loss_db(10.0, 10_000.0)
        far = free_space_path_loss_db(10.0, 20_000.0)
        self.assertAlmostEqual(far - near, 6.02, delta=0.01)

    def test_rejects_nonpositive_distance(self):
        with self.assertRaises(ValueError):
            free_space_path_loss_db(12.0, 0.0)


class TestAntennaGain(unittest.TestCase):
    def test_ku_dish(self):
        # Hand calc: lambda = 0.02498 m; G = 0.65*(pi*1.2/lambda)^2
        #          = 14 800 linear = 41.70 dBi
        self.assertAlmostEqual(
            antenna_gain_dbi(1.2, 12.0, efficiency=0.65), 41.70, delta=0.05)

    def test_bigger_dish_more_gain(self):
        small = antenna_gain_dbi(0.9, 12.0)
        big = antenna_gain_dbi(1.8, 12.0)
        self.assertAlmostEqual(big - small, 6.02, delta=0.01)


class TestNoiseAndFigureOfMerit(unittest.TestCase):
    def test_noise_temperature_from_nf(self):
        # NF = 0.8 dB -> F = 1.2023 -> T = 290*(F-1) = 58.66 K
        self.assertAlmostEqual(
            noise_temperature_from_noise_figure_db(0.8), 58.66, delta=0.1)

    def test_system_temperature_no_feed_loss(self):
        # T_sys = T_ant + T_rx = 35 + 58.66 = 93.66 K
        self.assertAlmostEqual(
            system_noise_temperature_k(35.0, 58.66, feed_loss_db=0.0),
            93.66, delta=0.1)

    def test_g_over_t(self):
        # G/T = 41.70 - 10log10(93.66) = 41.70 - 19.72 = 21.99 dB/K
        self.assertAlmostEqual(
            figure_of_merit_db_per_k(41.70, 93.66), 21.99, delta=0.05)


class TestCarrierToNoise(unittest.TestCase):
    def test_c_n0(self):
        # Hand calc: C/N0 = EIRP - FSPL + G/T + 228.60
        #                 = 50 - 205.63 + 22.0 + 228.60 = 94.97 dB-Hz
        self.assertAlmostEqual(
            carrier_to_noise_density_dbhz(50.0, 205.63, 22.0),
            94.97, delta=0.05)

    def test_c_n_in_transponder_bandwidth(self):
        # C/N = 94.97 - 10log10(36e6) = 94.97 - 75.56 = 19.41 dB
        self.assertAlmostEqual(
            carrier_to_noise_db(94.97, 36e6), 19.41, delta=0.05)

    def test_eb_n0_from_c_n0(self):
        # Eb/N0 = 94.97 - 10log10(45e6) = 94.97 - 76.53 = 18.44 dB
        self.assertAlmostEqual(
            eb_n0_from_c_n0_db(94.97, 45e6), 18.44, delta=0.05)

    def test_eb_n0_two_routes_agree(self):
        c_n0 = carrier_to_noise_density_dbhz(50.0, 205.63, 22.0)
        via_c_n0 = eb_n0_from_c_n0_db(c_n0, 45e6)
        via_c_n = eb_n0_from_c_n_db(carrier_to_noise_db(c_n0, 36e6),
                                    36e6, 45e6)
        self.assertAlmostEqual(via_c_n0, via_c_n, places=9)

    def test_margin(self):
        self.assertAlmostEqual(link_margin_db(18.44, 8.0), 10.44, delta=1e-9)
        self.assertLess(link_margin_db(5.0, 8.0), 0.0)


class TestHelpers(unittest.TestCase):
    def test_power_conversion(self):
        self.assertAlmostEqual(power_watts_to_dbw(200.0), 23.01, delta=0.01)
        self.assertAlmostEqual(power_watts_to_dbw(1.0), 0.0, places=9)

    def test_eirp(self):
        # 23.01 dBW + 51.36 dBi - 1.0 dB = 73.37 dBW
        self.assertAlmostEqual(eirp_dbw(23.01, 51.36, 1.0), 73.37,
                               delta=0.01)


class TestFullBudget(unittest.TestCase):
    def test_ku_downlink_closes_with_margin(self):
        result = compute_link_budget(
            eirp_dbw_value=50.0, frequency_ghz=12.0, distance_km=38_000.0,
            rx_dish_diameter_m=0.9, rx_efficiency=0.65,
            antenna_temp_k=35.0, receiver_noise_figure_db=0.8,
            other_losses_db=1.0,
            noise_bandwidth_hz=36e6, bit_rate_bps=45e6,
            required_eb_n0_db=8.0)
        # FSPL is frequency/range only: same hand value as above.
        self.assertAlmostEqual(result.path_loss_db, 205.63, delta=0.05)
        self.assertGreater(result.margin_db, 0.0)
        # Internal consistency: Eb/N0 from C/N0 must equal C/N route.
        self.assertAlmostEqual(
            result.eb_n0_db,
            result.c_n_db + 10 * math.log10(36e6 / 45e6), places=9)

    def test_budget_with_given_g_over_t(self):
        result = compute_link_budget(
            eirp_dbw_value=73.37, frequency_ghz=6.0, distance_km=38_000.0,
            g_over_t_db_per_k=-2.0, other_losses_db=0.5,
            noise_bandwidth_hz=36e6, bit_rate_bps=30e6,
            required_eb_n0_db=6.5)
        self.assertIsNone(result.rx_gain_dbi)
        self.assertAlmostEqual(result.path_loss_db, 199.61, delta=0.05)
        self.assertGreater(result.margin_db, 0.0)

    def test_missing_receive_spec_raises(self):
        with self.assertRaises(ValueError):
            compute_link_budget(
                eirp_dbw_value=50.0, frequency_ghz=12.0,
                distance_km=38_000.0, noise_bandwidth_hz=36e6,
                bit_rate_bps=45e6, required_eb_n0_db=8.0)


if __name__ == "__main__":
    unittest.main()
