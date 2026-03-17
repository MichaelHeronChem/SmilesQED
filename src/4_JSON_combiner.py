import os
import json
import glob


def combine_json_files(
    input_dir="data/processed", output_file="data/combined_molecules.json"
):
    """Combines all individual molecule JSON files into a single master JSON."""

    combined_data = {}

    # Use glob to recursively find all geometries_*.json files in the subdirectories
    search_pattern = os.path.join(input_dir, "**", "geometries_*.json")
    json_files = glob.glob(search_pattern, recursive=True)

    if not json_files:
        print(f"No JSON files found in {input_dir}")
        return

    success_count = 0
    for file_path in json_files:
        try:
            with open(file_path, "r") as f:
                mol_data = json.load(f)

                # Use the InChiKey as the main dictionary key for fast lookups later
                inchikey = mol_data.get("InChiKey")
                if inchikey:
                    combined_data[inchikey] = mol_data
                    success_count += 1
                else:
                    print(f"Warning: No 'InChiKey' found in {file_path}")
        except json.JSONDecodeError:
            print(f"Error: Could not decode JSON in {file_path}")
        except Exception as e:
            print(f"Error reading {file_path}: {e}")

    # Ensure output directory exists (though 'data/' should already exist)
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    # Write the combined dictionary to the output file
    print("Writing combined data to disk...")
    with open(output_file, "w") as f:
        json.dump(combined_data, f, indent=4)

    print(f"Successfully combined {success_count} molecules into {output_file}")


if __name__ == "__main__":
    combine_json_files()
