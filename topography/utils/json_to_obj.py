import json
import numpy as np
from scipy.spatial import Delaunay


def convert_json_to_obj_triangulated(
    json_filepath, obj_filepath, xy_scale_factor=10000.0
):
    """
    Converts JSON elevation data to a triangulated OBJ mesh file using Delaunay,
    ensuring a continuous surface without gaps for non-grid data.

    Args:
        json_filepath (str): Path to the input JSON file.
        obj_filepath (str): Path for the output OBJ file.
        xy_scale_factor (float): Factor to scale latitude/longitude differences.
                                 Adjust this based on the visual result in Blender.
    """
    try:
        with open(json_filepath, "r") as f:
            data = json.load(f)
        print(f"Successfully loaded {len(data)} data points from {json_filepath}")
    except FileNotFoundError:
        print(f"Error: JSON file not found at {json_filepath}")
        return
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from {json_filepath}. Check file format.")
        return
    except Exception as e:
        print(f"An unexpected error occurred loading JSON: {e}")
        return

    if not data:
        print("Error: No data found in JSON file.")
        return

    # --- 1. Prepare Data for Triangulation ---
    vertices_3d = []
    points_2d_scaled = []  # For Delaunay triangulation (needs scaled XY)
    elevations = []
    original_indices = {}  # Map original index to vertex data for lookup if needed

    try:
        # Find min lat/lon for centering *before* scaling
        min_lat = min(p["location"]["lat"] for p in data)
        min_lng = min(p["location"]["lng"] for p in data)
        print(f"Data bounds: Lat ~{min_lat}, Lon ~{min_lng}")
        print(f"Using XY scale factor: {xy_scale_factor}")

        for i, point in enumerate(data):
            lat = point["location"]["lat"]
            lng = point["location"]["lng"]
            elevation = point["elevation"]

            # Handle potential missing elevation data gracefully
            if elevation is None:
                print(
                    f"Warning: Missing elevation for point {i} at ({lat},{lng}). Using Z=0."
                )
                elevation = 0.0

            # Calculate scaled X and Y for the 2D plane used by Delaunay
            x_scaled = (lng - min_lng) * xy_scale_factor
            y_scaled = (lat - min_lat) * xy_scale_factor

            # Store the 3D vertex coordinates (X, Y scaled, Z is elevation)
            vertices_3d.append((x_scaled, y_scaled, elevation))
            # Store the 2D points for Delaunay
            points_2d_scaled.append([x_scaled, y_scaled])
            # Keep track of elevations separately if needed (not strictly necessary here)
            elevations.append(elevation)
            original_indices[i] = {"lat": lat, "lng": lng, "ele": elevation}

    except KeyError:
        print(
            "Error: Data points missing 'location', 'lat', 'lng', or 'elevation' keys. Aborting."
        )
        return
    except TypeError as e:
        print(f"Error: Non-numeric location/elevation data found: {e}. Aborting.")
        return
    except Exception as e:
        print(f"An error occurred during data preparation: {e}")
        return

    if not vertices_3d:
        print("Error: No valid vertices could be prepared.")
        return

    # Convert to NumPy arrays for SciPy
    np_points_2d_scaled = np.array(points_2d_scaled)
    np_vertices_3d = np.array(vertices_3d)

    print(f"Prepared {len(np_vertices_3d)} vertices for processing.")

    # --- 2. Perform Delaunay Triangulation ---
    print("Performing Delaunay triangulation...")
    try:
        # Perform triangulation on the scaled 2D points
        tri = Delaunay(np_points_2d_scaled)
        print(f"Triangulation complete. Found {len(tri.simplices)} triangles.")
    except Exception as e:
        print(f"Error during Delaunay triangulation: {e}")
        print(
            "This might happen with degenerate input (e.g., all points collinear, duplicate points)."
        )
        print("Please check your input data.")
        return

    # tri.simplices contains arrays of indices referring to the original `np_points_2d_scaled` array,
    # which corresponds directly to our `np_vertices_3d` array order.

    # --- 3. Write OBJ file ---
    try:
        with open(obj_filepath, "w") as f:
            print(f"Writing OBJ file to {obj_filepath}...")

            # Optional: OBJ file header comments
            f.write(f"# OBJ file generated from {json_filepath}\n")
            f.write("# Triangulated using scipy.spatial.Delaunay\n")
            f.write(f"# Total vertices: {len(np_vertices_3d)}\n")
            f.write(f"# Total faces (triangles): {len(tri.simplices)}\n")
            f.write(f"# XY Scale Factor: {xy_scale_factor}\n")
            f.write("o ElevationMesh_Triangulated\n")  # Object name

            # --- Write Vertices (v) ---
            # Use the pre-calculated 3D vertices
            for i in range(len(np_vertices_3d)):
                v = np_vertices_3d[i]
                # Check for NaN or Inf values which can cause issues in Blender
                if np.isnan(v).any() or np.isinf(v).any():
                    print(
                        f"Warning: Vertex {i} contains NaN or Inf values {v}. Skipping or replacing."
                    )
                    # Option 1: Skip (might break faces) - Safer: replace with 0
                    # f.write(f"v 0.0 0.0 0.0\n")
                    # Option 2: Write as is (might cause import error in Blender)
                    # For now, let's write and see if Blender handles it, add warning
                    print(f"--> Writing potentially problematic vertex {i}: {v}")
                    f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
                else:
                    f.write(
                        f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n"
                    )  # Write vertex with precision

            print(f"Written {len(np_vertices_3d)} vertices.")

            # --- Write Faces (f) ---
            # Iterate through the triangles found by Delaunay
            # Each 'simplex' is a list of 3 vertex indices
            face_count = 0
            for simplex in tri.simplices:
                # Indices from Delaunay are 0-based, OBJ faces are 1-based
                v1 = simplex[0] + 1
                v2 = simplex[1] + 1
                v3 = simplex[2] + 1
                f.write(f"f {v1} {v2} {v3}\n")  # Define triangle face
                face_count += 1

            print(f"Written {face_count} triangle faces.")
            print(f"Successfully created OBJ file: {obj_filepath}")

    except IOError:
        print(f"Error: Could not write to file {obj_filepath}. Check permissions.")
    except Exception as e:
        print(f"An unexpected error occurred writing OBJ: {e}")


# --- Configuration ---
INPUT_JSON_FILE = "/home/wavefire/development/topography/data/elevation/project3.json"  # <--- CHANGE THIS to your JSON file path
OUTPUT_OBJ_FILE = "project3.obj"  # <--- CHANGE THIS
# Adjust this scale factor based on your data's lat/lon range vs elevation range
XY_COORDINATE_SCALE = 50000.0  # <--- ADJUST THIS SCALE FACTOR AS NEEDED

if __name__ == "__main__":
    convert_json_to_obj_triangulated(
        INPUT_JSON_FILE, OUTPUT_OBJ_FILE, XY_COORDINATE_SCALE
    )
