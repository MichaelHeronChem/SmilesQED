import os
import glob
import shutil
import subprocess

try:
    import tomllib  # Built-in in Python 3.11+
except ImportError:
    import tomli as tomllib  # Fallback for older Python versions


def load_config(config_path="config.toml"):
    """Loads settings from the TOML configuration file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file {config_path} not found.")
    with open(config_path, "rb") as f:
        return tomllib.load(f)


def prepare_and_submit_job(
    inchikey, input_xyz_path, config, template_path, output_base_dir
):
    """Prepares the directory, creates the SLURM script, and submits the job."""

    # Create working directory: data/machinary/CREST_geometries/CREST_<InChiKey>
    work_dir = os.path.join(output_base_dir, f"CREST_{inchikey}")
    os.makedirs(work_dir, exist_ok=True)

    # Copy the input geometry into the working directory to keep things self-contained
    local_xyz_path = os.path.join(work_dir, f"{inchikey}.xyz")
    shutil.copy(input_xyz_path, local_xyz_path)

    # Read the SLURM template
    with open(template_path, "r") as f:
        template_content = f.read()

    # Determine if the quick flag should be added
    use_quick = config["crest"].get("quick", False)
    quick_string = "-quick" if use_quick else ""

    # Format the template with parameters from the config
    slurm_content = template_content.format(
        job_name=inchikey,
        partition=config["slurm"]["partition"],
        threads=config["crest"]["threads"],
        memory=config["slurm"]["memory_per_cpu"],
        time=config["slurm"]["time"],
        gres_tmp=config["slurm"].get("gres_tmp", "tmp:20G"),
        input_xyz=f"{inchikey}.xyz",
        model=config["crest"]["model"],
        solvation_model=config["crest"]["solvation_model"],
        solvent=config["crest"]["solvent"],
        ewin=config["crest"]["ewin"],
        quick_flag=quick_string,  # <--- PASS THE FLAG HERE
    )

    # Save the formatted SLURM script
    slurm_script_path = os.path.join(work_dir, "submit.slurm")
    with open(slurm_script_path, "w") as f:
        f.write(slurm_content)

    # Submit the job using subprocess from within the working directory
    try:
        result = subprocess.run(
            ["sbatch", "submit.slurm"],
            cwd=work_dir,
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"Submitted {inchikey}: {result.stdout.strip()}")
    except subprocess.CalledProcessError as e:
        print(f"Failed to submit {inchikey}. Error: {e.stderr.strip()}")


def bulk_submit_pipeline(
    input_dir="data/machinary/RDKit_geometries",
    output_dir="data/machinary/CREST_geometries",
    template_path="src/bash/crest.sh",
    config_path="config.toml",
):
    """Orchestrates the bulk submission of CREST jobs."""
    config = load_config(config_path)

    # Find all XYZ files in the RDKit directory
    search_pattern = os.path.join(input_dir, "*.xyz")
    xyz_files = glob.glob(search_pattern)

    if not xyz_files:
        print(f"No .xyz files found in {input_dir}")
        return

    for xyz_path in xyz_files:
        # Extract InChiKey from filenames like "RDKit_INCHIKEY.xyz"
        filename = os.path.basename(xyz_path)
        inchikey = filename.replace("RDKit_", "").replace(".xyz", "")

        prepare_and_submit_job(inchikey, xyz_path, config, template_path, output_dir)


if __name__ == "__main__":
    bulk_submit_pipeline()
