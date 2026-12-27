"""Check whether the wind stays steady long enough for smog to reach a barangay."""
import pandas as pd
from rate_barangays import (rate_barangays, bearing_and_distance, angle_difference,
                            CRATER_LAT, CRATER_LON, CONE_DEG, MAX_RELIABLE_HOURS)


def stays_downwind(bearing, distance_km, winds, start):
    """True if the wind carries the smog all the way to the barangay.

    We follow the smog one hour at a time and add up how far it has moved.
    `winds` is a list of (speed, direction) pairs, one per hour."""
    travelled_km = 0

    for hour in range(start, start + MAX_RELIABLE_HOURS):
        if hour >= len(winds):
            return False   # no more wind data, so we can't be sure

        speed, direction = winds[hour]
        if pd.isna(speed) or pd.isna(direction):
            return False   # this reading is missing, so we can't be sure

        wind_to = (direction + 180) % 360
        if angle_difference(bearing, wind_to) > CONE_DEG:
            return False   # the wind turned away

        travelled_km += speed * 3.6   # 1 m/s = 3.6 km per hour
        if travelled_km >= distance_km:
            return True    # the smog arrived

    return False           # the wind was too slow to arrive in time


def rate_with_stability(barangays, winds, start, flux):
    """Rate every barangay for hour `start`, then downgrade YELLOW/RED to
    UNCERTAIN if the wind turns away, slows down too much, or has missing data
    before the smog could arrive."""
    speed, direction = winds[start]
    result = rate_barangays(barangays, direction, speed, flux)
    for i in range(len(result)):
        if result.loc[i, "rating"] in ("YELLOW", "RED"):
            b = barangays.iloc[i]
            bearing, distance_km = bearing_and_distance(CRATER_LAT, CRATER_LON, b["lat"], b["lon"])
            if not stays_downwind(bearing, distance_km, winds, start):
                result.loc[i, "rating"] = "UNCERTAIN"
    return result