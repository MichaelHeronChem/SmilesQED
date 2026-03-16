import os
import csv
from rdkit import Chem
from rdkit.Chem import AllChem


def generate_3d_geometry(smiles):
    """Generates 3D coordinates for a SMILES string using ETKDG."""
    mol = Chem.MolFromSmiles(smiles)
    if mol:
        mol = Chem.AddHs(mol)  # Adds hydrogens for realistic geometry
        # ETKDG is the standard RDKit method for 3D coordinate generation
        params = AllChem.ETKDGv3()
        embed_status = AllChem.EmbedMolecule(mol, params)

        if embed_status == 0:
            AllChem.MMFFOptimizeMolecule(mol)  # Quick force-field refinement
            return mol
    return None


def process_geometry_pipeline(
    input_path="data/processed/dictionary.tsv",
    output_dir="data/machinary/MM_geometries",
):
    """Reads dictionary and generates XYZ files named by InChiKey."""
    os.makedirs(output_dir, exist_ok=True)

    if not os.path.exists(input_path):
        print(f"Error: Dictionary file {input_path} not found.")
        return

    with open(input_path, "r") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            inchikey = row["InChiKey"]
            smiles = row["SMILES"]

            mol = generate_3d_geometry(smiles)
            if mol:
                output_file = os.path.join(output_dir, f"{inchikey}.xyz")
                Chem.MolToXYZFile(mol, output_file)
            else:
                print(f"Warning: Geometry generation failed for {inchikey}")


if __name__ == "__main__":
    process_geometry_pipeline()
