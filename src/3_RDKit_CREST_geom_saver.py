import os
import json
import csv
import shutil
import glob


def parse_conformers(conf_path, energies_path):
    """Splits a multi-structure XYZ file and maps each to its relative energy."""
    conformers = {}
    energies = []

    # Parse relative energies (e.g. ['0.000', '0.219', ...])
    if os.path.exists(energies_path):
        with open(energies_path, "r") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    energies.append(parts[1])

    # Parse multi-structure XYZ
    if os.path.exists(conf_path):
        with open(conf_path, "r") as f:
            lines = f.readlines()

        idx = 0
        conf_idx = 0
        while idx < len(lines):
            line = lines[idx].strip()
            if not line:
                idx += 1
                continue

            try:
                num_atoms = int(line)
                # Extract the entire XYZ block for this conformer (N + 2 lines)
                block_lines = lines[idx : idx + num_atoms + 2]
                block_str = "".join(block_lines)

                # Match with relative energy or fallback to absolute energy from comment line
                if conf_idx < len(energies):
                    energy_val = energies[conf_idx]
                else:
                    energy_val = lines[idx + 1].strip()

                # Incorporate kcalmol-1 in the key name
                key = f"CREST_conformer_{energy_val}_kcalmol-1.xyz"
                conformers[key] = block_str

                idx += num_atoms + 2
                conf_idx += 1
            except ValueError:
                # If the line isn't an integer, move forward
                idx += 1
    return conformers


def process_molecule(inchikey, smiles, rdkit_dir, crest_base_dir, output_base_dir):
    """Collates data for a single molecule and saves it in a dedicated folder."""

    # 1. Create output directory: data/processed/<InChiKey>/
    mol_out_dir = os.path.join(output_base_dir, inchikey)
    os.makedirs(mol_out_dir, exist_ok=True)

    # Input paths
    rdkit_xyz_path = os.path.join(rdkit_dir, f"RDKit_{inchikey}.xyz")
    crest_dir = os.path.join(crest_base_dir, f"CREST_{inchikey}")

    crest_best_path = os.path.join(crest_dir, "crest_best.xyz")
    crest_conf_path = os.path.join(crest_dir, "crest_conformers.xyz")
    crest_energies_path = os.path.join(crest_dir, "crest.energies")

    # Helper function to safely read file content
    def read_file(path):
        if os.path.exists(path):
            with open(path, "r") as f:
                return f.read()
        print(f"Warning: Missing file for {inchikey} -> {path}")
        return None

    # 2. Build JSON data structure
    molecule_data = {
        "InChiKey": inchikey,
        "SMILES": smiles,
        "RDKit_xyz": read_file(rdkit_xyz_path),
        "CREST_best_xyz": read_file(crest_best_path),
        "CREST_energies": read_file(crest_energies_path),
    }

    # Extract and separate conformers
    separated_conformers = parse_conformers(crest_conf_path, crest_energies_path)
    if separated_conformers:
        molecule_data.update(separated_conformers)
    else:
        print(f"Warning: Could not parse conformers for {inchikey}")

    # 3. Write data to geometries_<InChiKey>.json
    json_path = os.path.join(mol_out_dir, f"geometries_{inchikey}.json")
    with open(json_path, "w") as f:
        json.dump(molecule_data, f, indent=4)

    # 4. Copy and rename SLURM/CREST files into a "crest" subfolder
    crest_out_dir = os.path.join(mol_out_dir, "crest")
    os.makedirs(crest_out_dir, exist_ok=True)

    submit_path = os.path.join(crest_dir, "submit.slurm")
    if os.path.exists(submit_path):
        shutil.copy(submit_path, os.path.join(crest_out_dir, "CREST_submit.sh"))

    # Find crest_<number>.out using glob
    out_files = glob.glob(os.path.join(crest_dir, "crest_*.out"))
    if out_files:
        # If multiple exist (e.g., job was restarted), take the first one
        shutil.copy(out_files[0], os.path.join(crest_out_dir, "CREST.out"))

    return True


def init_json_pipeline(
    dict_path="data/dictionary.tsv",
    rdkit_dir="data/machinary/RDKit_geometries",
    crest_base_dir="data/machinary/CREST_geometries",
    output_base_dir="data/processed",
):
    """Reads the dictionary and collates all data into molecule-specific directories."""

    if not os.path.exists(dict_path):
        print(f"Error: Dictionary file {dict_path} not found.")
        return

    success_count = 0
    with open(dict_path, "r") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            inchikey = row["InChiKey"]
            smiles = row["SMILES"]

            if process_molecule(
                inchikey, smiles, rdkit_dir, crest_base_dir, output_base_dir
            ):
                success_count += 1

    print(
        f"Successfully processed {success_count} molecules into {output_base_dir}/<InChiKey>/"
    )


if __name__ == "__main__":
    init_json_pipeline()
