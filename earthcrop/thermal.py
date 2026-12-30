"""Growing degree days from daily minimum and maximum air temperature."""
import math


def degree_days(tmin, tmax, base=8.0, upper=None):
    """Degree days (°C day) for one day.

    Both temperatures are first limited to the range from base to upper. The result
    is their mean minus base. Leave upper as None for no upper limit.
    """
    if not all(math.isfinite(v) for v in (tmin, tmax, base)):
        raise ValueError("Temperatures must be finite numbers.")
    if tmin > tmax:
        raise ValueError(f"Minimum temperature {tmin} is above the maximum {tmax}.")
    limit = math.inf if upper is None else upper
    if not limit > base:
        raise ValueError("The upper limit must be above the base temperature.")
    low, high = (min(max(v, base), limit) for v in (tmin, tmax))
    return (low + high) / 2 - base


def season(days, base=8.0, upper=None):
    """Running total of degree days for a sequence of (tmin, tmax) pairs."""
    total, totals = 0.0, []
    for tmin, tmax in days:
        total += degree_days(tmin, tmax, base, upper)
        totals.append(total)
    return totals
