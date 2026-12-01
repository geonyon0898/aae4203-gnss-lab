# AAE4203 GNSS positioning lab

A GNSS positioning lab comparing differential GPS (DGPS), kinematic RTK, and standalone positioning using RTKLIB EX 2.5.0. The repository includes the processing configuration, an analysis script, synthetic example tracks, and aggregate results from the recorded experiment.

## Recorded experiment

| Solution | Epochs | RTKLIB solution quality |
| --- | ---: | --- |
| Supplied DGPS | 2,146 | 2,146 DGPS (Q=4) |
| Reprocessed DGPS | 2,146 | 2,146 DGPS (Q=4) |
| Reprocessed kinematic | 2,146 | 2,144 RTK float (Q=2), 2 DGPS (Q=4) |
| Reprocessed standalone | 2,146 | 2,146 single-point (Q=5) |

Each run covers 229.7 seconds. The kinematic replay reproduced the quality counts shown in the lab’s RTKPLOT output. The DGPS replay produced estimates at the same epochs as the supplied solution, with differences in the estimated positions. Quality codes describe the solution type. Absolute accuracy would require an independent reference trajectory.

The [lab summary](results/lab-summary.json) contains aggregate counts and available median satellite counts. This public copy uses synthetic tracks in place of the recorded trajectories.

## Try the plotting workflow

![Two synthetic oval tracks with smooth and noisy examples in a common east–north frame](examples/synthetic-ground-tracks.png)

Python 3.10 or later is required. The [example files](examples/) use invented timestamps, coordinates, and quality values.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/analyze_tracks.py \
  --track 'Synthetic smooth track' examples/synthetic-smooth.pos \
  --track 'Synthetic noisy track' examples/synthetic-noisy.pos \
  --output-dir generated/demo
```

The script reads RTKLIB `.pos` files with GPST timestamps and WGS84 latitude and longitude in decimal degrees. The first epoch of the first track defines a common local east–north origin. The output includes an equal-scale plot and a JSON summary.

## Reprocess local RINEX files

Build [`rnx2rtkp` from RTKLIB EX 2.5.0](https://github.com/rtklibexplorer/RTKLIB/tree/v2.5.0/app/consapp/rnx2rtkp). The experiment replay used tag `v2.5.0`, commit `8dfabc9a106b2e74c069bc80f0d7743f314e6ab4`. With GCC and Make on Linux, run `make -C app/consapp/rnx2rtkp/gcc LDLIBS=-lm` from the RTKLIB source root.

From this repository’s root, supply a rover observation file, a base observation file that covers the same time span, and one or more navigation files. Substitute your local filenames in the example.

```sh
./scripts/postprocess.sh /absolute/path/to/rnx2rtkp \
  local-data/rover.obs local-data/base.obs local-data/rover.nav
```

The [processing configuration](config/postprocess.conf) uses a 15° elevation mask, broadcast ephemerides, broadcast ionosphere correction, and the Saastamoinen troposphere model. It enables GPS, GLONASS, Galileo, QZSS, and BeiDou. DGPS and kinematic processing read the base position from the RINEX header. The standalone run uses only rover observations and the navigation files.

Solutions are written to `generated/single.pos`, `generated/dgps.pos`, and `generated/kinematic.pos`. Pass those files to `analyze_tracks.py` to compare your own solutions. Git ignores `local-data/` and `generated/`.
