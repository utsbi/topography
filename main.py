import json
import math
import os
from typing import List, Tuple

import googlemaps
import pyproj
from dotenv import load_dotenv

load_dotenv()
client = googlemaps.Client(key=os.getenv("GOOGLE_MAPS_API_KEY"))


def interpolate_coords(
    lon1: float, lat1: float, lon2: float, lat2: float, interval_meters: int
) -> List[Tuple[float, float]]:
    """
    Calculates intermediate coordinates along a great-circle path between two points
    at a specified interval in meters.

    Uses the WGS84 ellipsoid for calculations.

    Args:
        lon1: Longitude of the starting point (in degrees).
        lat1: Latitude of the starting point (in degrees).
        lon2: Longitude of the ending point (in degrees).
        lat2: Latitude of the ending point (in degrees).
        interval_meters: The distance interval between points along the path (in meters).
                         Must be a positive integer.

    Returns:
        A list of (longitude, latitude) tuples representing the coordinates
        along the path, including the start and end points. Returns just the
        start and end point if interval is non-positive or larger than the
        total distance. Returns just the start point if start and end are identical.
    """

    if interval_meters <= 0:
        print("Warning: Interval must be positive. Returning start and end points.")
        # Return start and end, handling potential identical points
        if math.isclose(lon1, lon2) and math.isclose(lat1, lat2):
            return [(lon1, lat1)]
        else:
            return [(lon1, lat1), (lon2, lat2)]

    # Define the geodetic calculator using the WGS84 ellipsoid
    geod = pyproj.Geod(ellps="WGS84")

    # Calculate the total distance and azimuths between the two points
    # az12: azimuth from point 1 to 2
    # az21: azimuth from point 2 to 1
    # dist: distance in meters
    az12, az21, total_distance_meters = geod.inv(lon1, lat1, lon2, lat2)

    # Handle cases where points are identical or interval is too large
    if total_distance_meters == 0:
        return [(lon1, lat1)]
    if interval_meters >= total_distance_meters:
        return [(lon1, lat1), (lon2, lat2)]

    # List to store the resulting coordinates
    result_coords = [(lon1, lat1)]  # Start with the initial point

    # Calculate intermediate points
    current_distance = interval_meters
    while current_distance < total_distance_meters:
        # Calculate the next point along the path
        # geod.fwd returns lon, lat, back_azimuth
        lon_intermediate, lat_intermediate, _ = geod.fwd(
            lon1, lat1, az12, current_distance
        )
        result_coords.append((lon_intermediate, lat_intermediate))
        current_distance += interval_meters

    # Always add the final destination point to ensure it's included
    result_coords.append((lon2, lat2))

    return result_coords


def main() -> None:
    corner1 = (30.7148376, -95.3579872)
    corner2 = (30.7119295, -95.3568189)
    corner3 = (30.7108213, -95.3582511)
    corner4 = (30.7131489, -95.3601704)
    tgt = (30.71183333, -95.35805556)
    # elevation = client.elevation(tgt)
    north = interpolate_coords(corner1[1], corner1[0], corner2[1], corner2[0], 1)
    east = interpolate_coords(corner2[1], corner2[0], corner3[1], corner3[0], 1)
    south = interpolate_coords(corner3[1], corner3[0], corner4[1], corner4[0], 1)
    west = interpolate_coords(corner4[1], corner4[0], corner1[1], corner1[0], 1)

    data = []

    for coord in north:
        temp = (coord[1], coord[0])
        print(client.elevation(temp))
        data.append(temp)

    with open("project2.json", "w") as f:
        json.dump(data, f, indent=4)


if __name__ == "__main__":
    main()
