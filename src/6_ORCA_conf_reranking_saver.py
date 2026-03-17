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


def parse_orca_out(filepath):
    """Extracts final energy and checks SCF convergence from an ORCA output file."""
    energy = None
    converged = False

    if not os.path.exists(filepath):
        return None, False

    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if "FINAL SINGLE POINT ENERGY" in line:
                energy = float(line.split()[-1])
            if "SUCCESSFULLY CONVERGED" in line or "SCF CONVERGED AFTER" in line:
                converged = True

    return energy, converged


def process_orca_pipeline(
    machinery_dir="data/machinary/ORCA_conformer_reranking",
    processed_dir="data/processed",
    config_path="config.toml",
):
    """Parses ORCA outputs, copies files, and updates the JSON with comparative energies."""

    # Load calculation details from config
    config = load_config(config_path)
    calc_details = {"functional": "unknown", "solvation": "unknown", "type": "sp"}

    if config and "orca" in config:
        calc_details["functional"] = config["orca"].get("functional", "unknown")

        # Combine solvation method and solvent if both exist
        solvation_method = config["orca"].get("solvation", "")
        solvent = config["orca"].get("solvent", "")
        if solvation_method and solvent:
            calc_details["solvation"] = f"{solvation_method} ({solvent})"
        else:
            calc_details["solvation"] = solvation_method or "none"

    # Find all molecule directories in the machinery folder
    mol_dirs = glob.glob(os.path.join(machinery_dir, "*"))

    for mol_dir in mol_dirs:
        if not os.path.isdir(mol_dir):
            continue

        inchikey = os.path.basename(mol_dir)
        json_path = os.path.join(processed_dir, inchikey, f"geometries_{inchikey}.json")

        if not os.path.exists(json_path):
            continue

        with open(json_path, "r") as f:
            mol_data = json.load(f)

        # Add calculation details to the JSON
        mol_data["calculation_details"] = calc_details

        # Initialize the comparative energies dictionary with the new key name
        if "orca_sp_energies" not in mol_data:
            mol_data["orca_sp_energies"] = {}

        # Iterate through conformer subdirectories
        conf_dirs = glob.glob(os.path.join(mol_dir, "conformer_*"))
        orca_results = {}

        for conf_dir in conf_dirs:
            energy_str = os.path.basename(conf_dir).replace("conformer_", "")

            out_path = os.path.join(conf_dir, "orca.out")
            inp_path = os.path.join(conf_dir, "orca.inp")
            gbw_path = os.path.join(conf_dir, "orca.gbw")

            # 1. Check convergence and extract energy
            orca_energy, converged = parse_orca_out(out_path)

            if not converged:
                print(
                    f"⚠️ Warning: SCF did not converge for {inchikey} (Conformer {energy_str})"
                )

            if orca_energy is not None:
                orca_results[energy_str] = {
                    "CREST_relative_kcalmol": float(energy_str),
                    "ORCA_absolute_Eh": orca_energy,
                    "SCF_converged": converged,
                }

            # 2. Copy files to the processed directory
            dest_dir = os.path.join(
                processed_dir, inchikey, "orca_conformer_spe", f"conformer_{energy_str}"
            )
            os.makedirs(dest_dir, exist_ok=True)

            for file_to_copy in [out_path, inp_path, gbw_path]:
                if os.path.exists(file_to_copy):
                    shutil.copy(file_to_copy, dest_dir)

        # 3. Calculate relative ORCA energies (in kcal/mol)
        if orca_results:
            min_orca_e = min(res["ORCA_absolute_Eh"] for res in orca_results.values())

            for energy_str, res in orca_results.items():
                rel_e_hartree = res["ORCA_absolute_Eh"] - min_orca_e
                res["ORCA_relative_kcalmol"] = round(
                    rel_e_hartree * HARTREE_TO_KCALMOL, 4
                )
                mol_data["orca_sp_energies"][energy_str] = res

        # 4. Save updated JSON
        with open(json_path, "w") as f:
            json.dump(mol_data, f, indent=4)

    print("Done! All available ORCA results have been processed and JSONs updated.")


if __name__ == "__main__":
    process_orca_pipeline()
