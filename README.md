# AAE4203 GNSS positioning lab

Compare differential GPS (DGPS), kinematic RTK, and standalone single-point positioning with RTKLIB EX 2.5.0. The repository provides a plotting demo with synthetic tracks, a configuration for reprocessing local RINEX files, and aggregate results from the lab recording.

## Recorded experiment

| Solution | Epochs | RTKLIB solution quality | Median satellites |
| --- | ---: | --- | ---: |
| Supplied DGPS | 2,146 | 2,146 DGPS (Q=4) | 23 |
| Reprocessed DGPS | 2,146 | 2,146 DGPS (Q=4) | — |
| Reprocessed kinematic | 2,146 | 2,144 RTK float (Q=2), 2 DGPS (Q=4) | 21 |
| Reprocessed standalone | 2,146 | 2,146 single-point (Q=5) | 28 |

Each run spans 229.7 seconds. The kinematic replay reproduced the quality counts in the lab’s RTKPLOT output, with 99.91% float epochs. The DGPS replay used the same epochs as the supplied solution and produced different position estimates. Quality codes describe the solution type. Measuring absolute accuracy requires an independent reference trajectory. [Lab summary](results/lab-summary.json)

## Try the plotting workflow

![Two synthetic oval tracks with smooth and noisy examples in a common east–north frame](examples/synthetic-ground-tracks.png)

Use Python 3.10 or later and run these commands from the repository root in a POSIX shell. The demo uses invented timestamps, coordinates, and quality values. [Example files](examples/) · [Python dependencies](requirements.txt)

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/analyze_tracks.py \
  --track 'Synthetic smooth track' examples/synthetic-smooth.pos \
  --track 'Synthetic noisy track' examples/synthetic-noisy.pos \
  --output-dir generated/demo
```

The command writes `generated/demo/ground-tracks.png` and `generated/demo/summary.json`. Each supplied example has 81 epochs. For your own tracks, use RTKLIB `.pos` files with GPST date/time fields and WGS84 positions in decimal degrees and ellipsoidal height. Give each track a distinct label. The first epoch of the first track sets the common local east–north origin. [Plotting script](scripts/analyze_tracks.py)

## Reprocess local RINEX files

The replay used RTKLIB EX 2.5.0, tag `v2.5.0`, commit `8dfabc9a106b2e74c069bc80f0d7743f314e6ab4`. With GCC and Make on Linux, build `rnx2rtkp` from the RTKLIB source root. [RTKLIB EX 2.5.0 source](https://github.com/rtklibexplorer/RTKLIB/tree/v2.5.0/app/consapp/rnx2rtkp)

```sh
make -C app/consapp/rnx2rtkp/gcc LDLIBS=-lm
```

From this repository’s root, pass rover observations, base observations covering the rover’s time span, and the navigation files for the desired constellations. The base RINEX header supplies the reference position. Replace the example filenames with your local files.

```sh
./scripts/postprocess.sh /absolute/path/to/rnx2rtkp \
  local-data/rover.obs local-data/base.obs local-data/rover.nav
```

| Output | Mode | Observation inputs |
| --- | --- | --- |
| `generated/single.pos` | Standalone | Rover |
| `generated/dgps.pos` | Differential GPS | Rover and base |
| `generated/kinematic.pos` | Kinematic RTK | Rover and base |

The configuration uses a 15° elevation mask, broadcast ephemerides and ionosphere corrections, and the Saastamoinen troposphere model. It enables GPS, GLONASS, Galileo, QZSS, and BeiDou. Git ignores `local-data/` and `generated/`. [Processing script](scripts/postprocess.sh) · [RTKLIB configuration](config/postprocess.conf)
