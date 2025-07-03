import json
from typing import cast, List
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D


def visualize_topography() -> None:
    # Load the JSON data
    with open("data/elevation/project3.json", "r") as f:
        data = json.load(f)

    # Extract coordinates and elevations
    lats: List[float] = []
    lngs: List[float] = []
    elevations: List[float] = []

    for point in data:
        if "location" in point and "elevation" in point:
            if "lat" in point["location"] and "lng" in point["location"]:
                lats.append(point["location"]["lat"])
                lngs.append(point["location"]["lng"])
                elevations.append(point["elevation"])

    # Create the 3D plot with larger figure size for better spread
    fig = plt.figure(figsize=(24, 20))
    ax = cast(Axes3D, fig.add_subplot(111, projection="3d"))

    # Set the axis limits to spread out the points more
    try:
        # Use tuple instead of list for set_box_aspect
        ax.set_box_aspect((20.0, 20.0, 2.0))
    except (AttributeError, TypeError):
        # Fallback for older matplotlib versions
        pass

    # Convert to numpy arrays for proper 3D plotting
    lngs_arr = np.array(lngs)
    lats_arr = np.array(lats)
    elevations_arr = np.array(elevations)

    # Plot the actual data points as a scatter plot
    scatter = ax.scatter(
        lngs_arr,
        lats_arr,
        elevations_arr,
        c=elevations_arr,
        cmap="viridis",
        marker="o",
        s=10,  # type: ignore
    )

    # Add a color bar
    fig.colorbar(scatter, ax=ax, shrink=0.5, aspect=5, label="Elevation (m)")

    # Set labels and title
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_zlabel("Elevation (m)")
    ax.set_title("3D Topographic Map - Raw Data Points")

    # Adjust the view angle
    ax.view_init(elev=30, azim=45)

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    visualize_topography()
