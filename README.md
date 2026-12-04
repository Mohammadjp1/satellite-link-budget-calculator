# Satellite Link Budget Calculator

A small, dependency-free Python tool that performs the link budget
calculations used every day in satellite ground-station and teleport
engineering — free-space path loss, antenna gain, EIRP, receiver noise,
G/T, C/N, Eb/N0 and link margin — for geostationary (GEO) links.

Pure Python 3, standard library only. No installation, no dependencies.

## What is a link budget?

A link budget is the accounting of every gain and loss a signal
experiences between a transmitter and a receiver: amplifier power,
antenna gains, the enormous spreading loss over ~38,000 km of free space,
receiver thermal noise, and the losses in between. Adding them all up in
decibels predicts the carrier-to-noise performance of the link, and
therefore whether the link **closes** — whether the receiver can decode
the signal at the required error rate, with margin to spare for rain
fade and ageing.

It is the first calculation made when designing a satellite service and
the first one checked when a live link misbehaves.

## The maths

All quantities are handled in decibels, as is standard in RF engineering.

| Quantity | Formula |
|---|---|
| Wavelength | `lambda = c / f` |
| Free-space path loss | `FSPL = 20*log10(4*pi*d/lambda)` = `92.45 + 20*log10(f_GHz) + 20*log10(d_km)` dB |
| Antenna gain (parabolic) | `G = eta * (pi*D/lambda)^2` |
| EIRP | `EIRP = P_tx + G_tx - L_feed` (dBW) |
| Noise temperature from NF | `T_e = 290 * (10^(NF/10) - 1)` K |
| System noise temperature | `T_sys = T_ant + T_rx` (plus feed-loss terms when present) |
| Figure of merit | `G/T = G_rx - 10*log10(T_sys)` dB/K |
| Carrier-to-noise density | `C/N0 = EIRP - FSPL - L_other + G/T + 228.6` dB-Hz |
| Carrier-to-noise ratio | `C/N = C/N0 - 10*log10(B)` dB |
| Energy per bit | `Eb/N0 = C/N0 - 10*log10(R_b)` dB |
| Link margin | `Margin = Eb/N0(achieved) - Eb/N0(required)` dB |

The constant 228.6 is `-10*log10(k)`, where `k` is Boltzmann's constant.

## Quick start

```bash
# Ku-band GEO downlink — the default worked example
python3 cli.py

# C-band GEO uplink worked example
python3 cli.py --scenario c-uplink

# Your own downlink: override any parameter
python3 cli.py --eirp-dbw 48 --dish-m 1.2 --data-rate-mbps 30

# Run the test suite
python3 -m unittest discover -s tests -v
```

## Example output

```
$ python3 cli.py
====================================================================
  Ku-band GEO DOWNLINK (satellite -> 0.9 m dish)
====================================================================
  Free-space path loss                          205.63  dB
  Receive antenna gain                           39.20  dBi
  System noise temperature                       93.66  K
  Figure of merit G/T                            19.49  dB/K
  Carrier-to-noise density C/N0                  91.46  dB-Hz
  Carrier-to-noise ratio C/N                     15.90  dB
  Eb/N0 achieved                                 14.93  dB
  Eb/N0 required                                  8.00  dB
  Link margin                                     6.93  dB
--------------------------------------------------------------------
  Verdict: LINK CLOSES (margin +6.93 dB over required Eb/N0)
```

```
$ python3 cli.py --scenario c-uplink
====================================================================
  C-band GEO UPLINK (7.3 m teleport dish -> satellite)
====================================================================
  HPA output power                               23.01  dBW (200 W)
  Uplink antenna gain (7.3 m @ 6 GHz)            51.37  dBi
  Feed / misc losses                              1.00  dB
  Earth-station EIRP                             73.38  dBW
--------------------------------------------------------------------
  Free-space path loss                          199.61  dB
  Figure of merit G/T (given)                    -2.00  dB/K
  Carrier-to-noise density C/N0                  99.87  dB-Hz
  Carrier-to-noise ratio C/N                     24.31  dB
  Eb/N0 achieved                                 25.10  dB
  Eb/N0 required                                  6.50  dB
  Link margin                                    18.60  dB
--------------------------------------------------------------------
  Verdict: LINK CLOSES (margin +18.60 dB over required Eb/N0)
```

Both examples are clear-sky, single-carrier budgets with realistic
parameters. A production budget would additionally account for rain fade
(ITU-R P.618), antenna pointing and polarisation losses, adjacent-
satellite interference and intermodulation products.

## Command-line options

`--scenario {ku-downlink, c-uplink}` selects a worked example. For the
downlink, any parameter can be overridden: `--eirp-dbw`, `--frequency-ghz`,
`--distance-km`, `--dish-m`, `--efficiency`, `--antenna-temp-k`,
`--noise-figure-db`, `--feed-loss-db`, `--other-losses-db`,
`--bandwidth-mhz`, `--data-rate-mbps`, `--required-ebn0-db`.
Run `python3 cli.py --help` for details.

## Using it as a library

```python
from link_budget import free_space_path_loss_db, compute_link_budget

free_space_path_loss_db(12.0, 38_000.0)   # -> 205.63 dB

result = compute_link_budget(
    eirp_dbw_value=50.0, frequency_ghz=12.0, distance_km=38_000.0,
    rx_dish_diameter_m=0.9, antenna_temp_k=35.0,
    receiver_noise_figure_db=0.8, noise_bandwidth_hz=36e6,
    bit_rate_bps=45e6, required_eb_n0_db=8.0)
result.margin_db                          # -> link margin in dB
```

## Project layout

```
link_budget.py            core calculation module
cli.py                    command-line interface
examples.py               the two worked scenarios
tests/test_link_budget.py unittest suite (hand-verified expected values)
```

## References

- G. Maral & M. Bousquet, *Satellite Communications Systems*, Wiley.
- T. Pratt, C. Bostian & J. Allnutt, *Satellite Communications*, Wiley.
- ITU-R P.618 — propagation data for Earth-space telecommunication systems.

## About the author

Built by **Mohammad Monirul Islam**, a Senior Satellite Network Engineer
(SES Satellites, Tokyo; previously Intelsat NOC), to demonstrate applied
satellite communications engineering — the same calculations used to
design, commission and troubleshoot real teleport links.

## Licence

MIT
