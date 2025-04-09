import json
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D
from matplotlib import cm


def visualize_topography():
    # Load the JSON data
    with open("project2_data.json", "r") as f:
        data = json.load(f)

    # Extract coordinates and elevations
    lats = []
    lngs = []
    elevations = []

    for point in data:
        if "location" in point and "elevation" in point:
            if "lat" in point["location"] and "lng" in point["location"]:
                lats.append(point["location"]["lat"])
                lngs.append(point["location"]["lng"])
                elevations.append(point["elevation"])

    # Create the 3D plot with larger figure size for better spread
    fig = plt.figure(figsize=(24, 20))
    ax = fig.add_subplot(111, projection="3d")

    # Set the axis limits to spread out the points more
    ax.set_box_aspect(
        [20, 20, 2]
    )  # Increased x and y spread while keeping z more compact

    # Plot the actual data points as a scatter plot
    scatter = ax.scatter(
        lngs, lats, elevations, c=elevations, cmap=cm.terrain, marker="o", s=10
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
