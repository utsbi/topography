import json
import math
import os

import googlemaps
import pyproj
from dotenv import load_dotenv
from googlemaps.elevation import elevation
from lat_lon_parser import parse

load_dotenv()
client = googlemaps.Client(key=os.getenv("GOOGLE_MAPS_API_KEY"))


def interpolate_coords(
    lon1: float, lat1: float, lon2: float, lat2: float, interval_meters: int
) -> list[tuple[float, float]]:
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
        A list of (latitude, longitude) tuples representing the coordinates
        along the path, including the start and end points. Returns just the
        start and end point if interval is non-positive or larger than the
        total distance. Returns just the start point if start and end are identical.
    """

    if interval_meters <= 0:
        print("Warning: Interval must be positive. Returning start and end points.")
        # Return start and end, handling potential identical points
        if math.isclose(lon1, lon2) and math.isclose(lat1, lat2):
            return [(lat1, lon1)]
        else:
            return [(lat1, lon1), (lat2, lon2)]

    # Define the geodetic calculator using the WGS84 ellipsoid
    geod = pyproj.Geod(ellps="WGS84")

    # Calculate the total distance and azimuths between the two points
    # az12: azimuth from point 1 to 2
    # az21: azimuth from point 2 to 1
    # dist: distance in meters
    az12, az21, total_distance_meters = geod.inv(lon1, lat1, lon2, lat2)

    # Handle cases where points are identical or interval is too large
    if total_distance_meters == 0:
        return [(lat1, lon1)]
    if interval_meters >= total_distance_meters:
        return [(lat1, lon1), (lat2, lon2)]

    # List to store the resulting coordinates
    result_coords = [(lat1, lon1)]  # Start with the initial point

    # Calculate intermediate points
    current_distance = interval_meters
    while current_distance < total_distance_meters:
        # Calculate the next point along the path
        # geod.fwd returns lon, lat, back_azimuth
        lon_intermediate, lat_intermediate, _ = geod.fwd(
            lon1, lat1, az12, current_distance
        )
        result_coords.append((lat_intermediate, lon_intermediate))
        current_distance += interval_meters

    # Always add the final destination point to ensure it's included
    result_coords.append((lat2, lon2))

    return result_coords


def generate_grid_inside_quadrilateral(
    corners: list[tuple[float, float]], spacing_meters: int = 1
) -> list[tuple[float, float]]:
    """
    Generate a grid of points inside a quadrilateral defined by four corners.

    Args:
        corners: List of four (latitude, longitude) tuples defining the corners.
        spacing_meters: Distance between adjacent points in the grid in meters.

    Returns:
        A list of (latitude, longitude) tuples representing all points in the grid.
    """
    # Define the geodetic calculator using the WGS84 ellipsoid
    geod = pyproj.Geod(ellps="WGS84")

    # Extract corners
    corner1, corner2, corner3, corner4 = corners

    # Create points along each pair of opposite sides
    grid_points = []

    # Number of divisions - get approximate width of quadrilateral
    _, _, width = geod.inv(corner1[1], corner1[0], corner2[1], corner2[0])
    _, _, height = geod.inv(corner2[1], corner2[0], corner3[1], corner3[0])

    # Calculate number of vertical divisions
    num_vertical = max(2, int(height / spacing_meters))

    # For each horizontal slice
    for i in range(num_vertical + 1):
        # Calculate points on left and right sides at the same relative position
        ratio = i / num_vertical

        # Interpolate on west side (corner4 to corner1)
        west_lat = corner4[0] + ratio * (corner1[0] - corner4[0])
        west_lon = corner4[1] + ratio * (corner1[1] - corner4[1])

        # Interpolate on east side (corner3 to corner2)
        east_lat = corner3[0] + ratio * (corner2[0] - corner3[0])
        east_lon = corner3[1] + ratio * (corner2[1] - corner3[1])

        # Create horizontal line between these two points
        line_points = interpolate_coords(
            west_lon, west_lat, east_lon, east_lat, spacing_meters
        )
        grid_points.extend(line_points)

    return grid_points


def dms_to_dec(dms: str) -> tuple[float, float]:
    left, right = dms.split(" ")
    return (parse(left), parse(right))


def main() -> None:
    TARGET_FILE = "data/elevation/project3.json"

    # Define corners in (lat, lon) format

    # Project 2 site
    # corner1 = (30.7148376, -95.3579872)  # Northwest
    # corner2 = (30.7119295, -95.3568189)  # Northeast
    # corner3 = (30.7108213, -95.3582511)  # Southeast
    # corner4 = (30.7131489, -95.3601704)  # Southwest

    # Jester
    # corner1 = (30.283463, -97.737425)  # Northwest
    # corner2 = (30.283217, -97.734023)  # Northeast
    # corner3 = (30.281408, -97.734316)  # Southeast
    # corner4 = (30.281661, -97.737586)  # Southwest

    corner1 = dms_to_dec("""29°28'17"N 95°28'57"W""")
    corner2 = dms_to_dec("""29°28'21"N 95°28'59"W""")
    corner3 = dms_to_dec("""29°28'22"N 95°28'53"W""")
    # corner4 = dms_to_dec("""29°28'20"N 95°28'51"W""")
    corner4 = dms_to_dec("""29°28'19"N 95°28'51"W""")

    corners = [corner1, corner2, corner3, corner4]

    # Generate a grid of points inside the quadrilateral with 1-meter spacing
    all_coords = generate_grid_inside_quadrilateral(corners)

    # Load existing results
    try:
        with open(TARGET_FILE, "r") as f:
            results = json.load(f)
    except Exception:
        results = []

    # Process in chunks to respect API limits
    for i in range(0, len(all_coords), 500):
        chunk = all_coords[i : i + 500]
        elevation_data = elevation(client, chunk)
        results = results + elevation_data
        print(
            f"Processed points {i} to {min(i + 500, len(all_coords))} of {len(all_coords)}"
        )

    # Save results
    with open(TARGET_FILE, "w") as f:
        json.dump(results, f, indent=4)


if __name__ == "__main__":
    main()
