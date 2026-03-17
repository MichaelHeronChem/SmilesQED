import os
import glob
import json
import subprocess

try:
    import tomllib
except ImportError:
    import tomli as tomllib


def load_config(config_path="config.toml"):
    """Loads settings from the TOML configuration file."""
    with open(config_path, "rb") as f:
        return tomllib.load(f)


def format_xyz_for_orca(xyz_string):
    """Strips the first two lines (atom count and comment) from an XYZ string."""
    lines = xyz_string.strip().split("\n")
    return "\n".join(lines[2:]) if len(lines) > 2 else ""


def create_orca_input(input_path, coords, config):
    """Generates an ORCA 6.1 compliant .inp file."""
    orca_cfg = config["orca"]
    threads = orca_cfg.get("threads", 8)

    components = [
        orca_cfg.get("functional", ""),
        orca_cfg.get("basis", ""),
        orca_cfg.get("keywords", ""),
    ]
    clean_method_line = " ".join([c.strip() for c in components if c.strip()])

    content = f"! {clean_method_line}\n"
    content += f"%pal nprocs {threads} end\n"
    content += f"%maxcore {int(orca_cfg['memory_per_core_gb'] * 1024)}\n"

    if "solvent" in orca_cfg:
        content += "%CPCM SMD TRUE\n"
        content += f'      SMDSOLVENT "{orca_cfg["solvent"]}"\n'
        content += "END\n"

    content += f"* xyz {orca_cfg['charge']} {orca_cfg['multiplicity']}\n{coords}\n*\n"

    with open(input_path, "w") as f:
        f.write(content)


def prepare_and_submit_orca_job(
    inchikey, energy, xyz_string, config, template_path, output_base_dir
):
    """Prepares the directory, creates inputs, and submits the SLURM job."""
    work_dir = os.path.join(output_base_dir, inchikey, f"conformer_{energy}")
    os.makedirs(work_dir, exist_ok=True)

    clean_coords = format_xyz_for_orca(xyz_string)
    create_orca_input(os.path.join(work_dir, "orca.inp"), clean_coords, config)

    with open(template_path, "r") as f:
        template_content = f.read()

    slurm_content = template_content.format(
        job_name=f"O_{inchikey[:6]}_{energy}",
        partition=config["slurm_orca"]["partition"],
        threads=config["orca"]["threads"],
        memory=config["slurm_orca"]["memory_per_cpu"],
        time=config["slurm_orca"]["time"],
        gres_tmp=config["slurm_orca"].get("gres_tmp", "tmp:10G"),
    )

    slurm_script_path = os.path.join(work_dir, "submit.slurm")
    with open(slurm_script_path, "w") as f:
        f.write(slurm_content)

    subprocess.run(
        ["sbatch", "submit.slurm"], cwd=work_dir, capture_output=True, check=True
    )
    print(f"Submitted {inchikey} (Conformer {energy})")


def bulk_submit_orca_pipeline(
    json_input_dir="data/processed",
    output_base_dir="data/machinary/ORCA_conformer_reranking",
    template_path="src/bash/orca.sh",
    config_path="config.toml",
):
    """Iterates through all generated JSONs and submits ORCA jobs for each conformer."""
    config = load_config(config_path)
    json_files = glob.glob(
        os.path.join(json_input_dir, "**", "geometries_*.json"), recursive=True
    )

    for json_path in json_files:
        with open(json_path, "r") as f:
            mol_data = json.load(f)

        inchikey = mol_data.get("InChiKey")
        if not inchikey:
            continue

        for key, xyz_string in mol_data.items():
            if key.startswith("CREST_conformer_") and key.endswith("_kcalmol-1.xyz"):
                energy_str = key.split("_")[2]
                prepare_and_submit_orca_job(
                    inchikey,
                    energy_str,
                    xyz_string,
                    config,
                    template_path,
                    output_base_dir,
                )


if __name__ == "__main__":
    bulk_submit_orca_pipeline()
