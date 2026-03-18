import os
import glob
import json
import shutil

try:
    import tomllib
except ImportError:
    import tomli as tomllib

HARTREE_TO_KCALMOL = 627.5095


def load_config(config_path="config.toml"):
    """Loads settings from the TOML configuration file."""
    if not os.path.exists(config_path):
        return None
    with open(config_path, "rb") as f:
        return tomllib.load(f)


def parse_orca_opt_out(filepath):
    """Extracts final energy and checks for 'HURRAY' optimization convergence."""
    energy = None
    converged = False

    if not os.path.exists(filepath):
        return None, False

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            # Look for the final energy. In an Opt, we want the LAST instance.
            if "FINAL SINGLE POINT ENERGY" in line:
                try:
                    energy = float(line.split()[-1])
                except (ValueError, IndexError):
                    pass
            # ORCA prints "*** HURRAY         ***" when optimization converges
            if "HURRAY" in line:
                converged = True

    return energy, converged


def read_xyz(filepath):
    """Reads the contents of an XYZ file."""
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    return None


def process_orca_opt_pipeline(
    machinery_dir="data/machinary/ORCA_geometry_optimisation",
    processed_dir="data/processed",
    config_path="config.toml",
):
    """
    Parses ORCA Opt outputs.
    Follows the Single Point script logic: Iterate JSON conformers -> Find Folders.
    """
    config = load_config(config_path)
    calc_details = {"functional": "unknown", "solvation": "unknown", "type": "opt"}

    if config and "orca_opt" in config:
        orca_cfg = config["orca_opt"]
        calc_details["functional"] = orca_cfg.get("functional", "unknown")
        solv = orca_cfg.get("solvation", "")
        slvnt = orca_cfg.get("solvent", "")
        calc_details["solvation"] = f"{solv} ({slvnt})" if slvnt else solv

    # Find all molecule JSONs in the processed directory
    json_files = glob.glob(
        os.path.join(processed_dir, "**", "geometries_*.json"), recursive=True
    )

    for json_path in json_files:
        with open(json_path, "r", encoding="utf-8") as f:
            mol_data = json.load(f)

        inchikey = mol_data.get("InChiKey")
        if not inchikey:
            continue

        print(f"Processing {inchikey}...")

        mol_data["calculation_details_opt"] = calc_details
        if "orca_opt_energies" not in mol_data:
            mol_data["orca_opt_energies"] = {}

        # Dictionary to store energies for relative calculation
        orca_results = {}

        # Look through JSON keys for conformers (Inspiration from SP script)
        for key in list(mol_data.keys()):
            if key.startswith("CREST_conformer_") and key.endswith("_kcalmol-1.xyz"):
                # Extract the energy string used for naming (e.g., 0.000)
                energy_str = key.split("_")[2]

                # Construct the path to the machinery folder
                conf_dir = os.path.join(
                    machinery_dir, inchikey, f"conformer_{energy_str}"
                )

                if not os.path.exists(conf_dir):
                    continue

                out_path = os.path.join(conf_dir, "orca.out")
                xyz_path = os.path.join(conf_dir, "orca.xyz")

                orca_energy, converged = parse_orca_opt_out(out_path)
                opt_xyz_content = read_xyz(xyz_path)

                if not converged:
                    print(
                        f"  ⚠️ Conformer {energy_str} did not converge (HURRAY not found)."
                    )

                if orca_energy is not None:
                    orca_results[energy_str] = {
                        "CREST_relative_kcalmol": float(energy_str),
                        "ORCA_absolute_Eh": orca_energy,
                        "OPT_converged": converged,
                    }

                    # Store optimized geometry in JSON
                    if opt_xyz_content:
                        mol_data[f"ORCA_opt_conformer_{energy_str}_kcalmol-1.xyz"] = (
                            opt_xyz_content
                        )

                    # Safely copy files to processed/
                    dest_dir = os.path.join(
                        processed_dir,
                        inchikey,
                        "orca_conformer_opt",
                        f"conformer_{energy_str}",
                    )
                    os.makedirs(dest_dir, exist_ok=True)

                    files_to_copy = [
                        "orca.out",
                        "orca.inp",
                        "orca.xyz",
                        "submit.slurm",
                        "orca.gbw",
                    ]
                    for fname in files_to_copy:
                        src = os.path.join(conf_dir, fname)
                        if os.path.exists(src):
                            try:
                                shutil.copy(src, dest_dir)
                            except Exception:
                                pass  # Likely disk quota or permission issue

        # Calculate relative energies if we found any results
        if orca_results:
            min_e = min(r["ORCA_absolute_Eh"] for r in orca_results.values())
            for e_str, r in orca_results.items():
                r["ORCA_relative_kcalmol"] = round(
                    (r["ORCA_absolute_Eh"] - min_e) * HARTREE_TO_KCALMOL, 4
                )
                mol_data["orca_opt_energies"][e_str] = r

        # Save the updated JSON
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(mol_data, f, indent=4)

    print("Done! ORCA Optimization data gathering complete.")


if __name__ == "__main__":
    process_orca_opt_pipeline()
