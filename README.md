# EarthCrop

Tools for designing and exploring crop simulations.

This is an early release. It calculates growing degree days, the accumulated
warmth that drives crop development. More tools will follow.

```
pip install earthcrop
```

## From the command line

Give it a daily weather CSV with the columns `date`, `tmin_c` and `tmax_c`.

```
earthcrop gdd weather.csv --base 8
```

The output is a CSV with the running total for each date. Add `--upper 30` to
limit high temperatures.

## From Python

```python
from earthcrop import degree_days, season

degree_days(10, 20, base=8)             # 7.0
season([(10, 20), (12, 24)], base=8)    # [7.0, 17.0]
```

Each day's minimum and maximum are limited to the range from the base to the upper
temperature. The day's value is their mean minus the base. Choose temperatures that
suit your crop and cultivar.

EarthCrop needs Python 3.11 or later and has no other dependencies.
It is released under the [MIT License](https://github.com/AbdelrahmanAmr3/EarthCrop/blob/main/LICENSE).
