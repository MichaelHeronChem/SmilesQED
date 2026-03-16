import os
import csv
from rdkit import Chem


def generate_inchikey(smiles):
    """Converts a SMILES string to an InChIKey."""
    mol = Chem.MolFromSmiles(smiles)
    if mol:
        return Chem.MolToInchiKey(mol)
    return None


def process_smiles_pipeline(
    input_path="data/input/smiles.txt", output_path="data/processed/dictionary.tsv"
):
    """Reads SMILES, generates InChIKeys, and saves to a TSV dictionary."""

    # Ensure output directory exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if not os.path.exists(input_path):
        print(f"Error: Input file {input_path} not found.")
        return

    with open(input_path, "r") as f_in, open(output_path, "w", newline="") as f_out:
        writer = csv.writer(f_out, delimiter="\t")
        writer.writerow(["InChiKey", "SMILES"])

        for line in f_in:
            smiles = line.strip()
            if not smiles:
                continue

            inchikey = generate_inchikey(smiles)
            if inchikey:
                writer.writerow([inchikey, smiles])
            else:
                print(f"Warning: Could not process SMILES: {smiles}")


if __name__ == "__main__":
    process_smiles_pipeline()
