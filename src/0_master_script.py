import subprocess
import sys
import time
import os
import re

# List of scripts in execution order
PIPELINE = [
    {"file": "src/modules/0_smiles_to_InChiKey_dictionary.py", "is_hpc": False},
    {"file": "src/modules/1_RDKit_geometries_from_smiles.py", "is_hpc": False},
    {"file": "src/modules/2_CREST_from_RDKit_geometries.py", "is_hpc": True},
    {"file": "src/modules/3_RDKit_CREST_geom_saver.py", "is_hpc": False},
    {"file": "src/modules/4_JSON_combiner.py", "is_hpc": False},
    {"file": "src/modules/5_ORCA_conformer_reranking.py", "is_hpc": True},
    {"file": "src/modules/6_ORCA_conf_reranking_saver.py", "is_hpc": False},
    {"file": "src/modules/7_ORCA_geometry_optimiser.py", "is_hpc": True},
    {"file": "src/modules/8_ORCA_geometry_opt_saver.py", "is_hpc": False},
]


def get_job_ids_from_output(output):
    """Parses Slurm job IDs from sbatch output."""
    return re.findall(r"batch job (\d+)", output)


def wait_for_jobs(job_ids, check_interval=30):
    """
    Blocks execution until specific Slurm job IDs reach a terminal state
    using sacct (Accounting).
    """
    if not job_ids:
        return

    print(f"Monitoring {len(job_ids)} jobs via sacct...")

    # States that mean the job is still active in the queue or on nodes
    active_states = {"PENDING", "RUNNING", "COMPLETING", "REQUEUED", "CONFIGURING"}

    while True:
        ids_str = ",".join(job_ids)
        # -X: ignore job steps (only show main job)
        # -n -p: no header, pipe-separated
        res = subprocess.run(
            ["sacct", "-j", ids_str, "-X", "--format=JobID,State", "-n", "-p"],
            capture_output=True,
            text=True,
        )

        lines = res.stdout.strip().split("\n")
        job_status_map = {}

        for line in lines:
            if not line.strip():
                continue
            parts = line.split("|")
            if len(parts) >= 2:
                jid, state = parts[0], parts[1]
                # Strip Slurm suffixes like '+' or trailing whitespace
                clean_state = state.split()[0].replace("+", "")
                job_status_map[jid] = clean_state

        still_running = [
            jid for jid, state in job_status_map.items() if state in active_states
        ]

        # Proceed only if all jobs are found in sacct and none are active
        if not still_running and len(job_status_map) >= len(job_ids):
            print("Status: All jobs have reached a terminal state.")

            # Identify non-successful finishes
            failures = [j for j, s in job_status_map.items() if s != "COMPLETED"]
            if failures:
                print(f"Warning: {len(failures)} jobs ended with non-COMPLETED status.")
                for jid in failures:
                    print(f"   - Job ID {jid}: {job_status_map[jid]}")
            break

        print(
            f"   ... {len(still_running)} jobs still active. Retrying in {check_interval}s."
        )
        time.sleep(check_interval)


def main():
    print("Starting Pipeline Orchestrator")
    print(f"Current Working Directory: {os.getcwd()}")

    for step in PIPELINE:
        script = step["file"]

        if not os.path.exists(script):
            print(f"Error: Script not found: {script}")
            sys.exit(1)

        print("\n" + "-" * 60)
        print(f"Executing Step: {script}")
        print("-" * 60)

        process = subprocess.run(
            [sys.executable, script], capture_output=True, text=True
        )

        if process.stdout:
            print(process.stdout)
        if process.stderr:
            print(process.stderr, file=sys.stderr)

        if process.returncode != 0:
            print(f"Error: {script} failed with return code {process.returncode}.")
            sys.exit(process.returncode)

        if step["is_hpc"]:
            job_ids = get_job_ids_from_output(process.stdout)
            if job_ids:
                wait_for_jobs(job_ids)
            else:
                print(
                    "Warning: Step marked as HPC but no job IDs were captured from output."
                )

    print("\n" + "=" * 60)
    print("Pipeline completed successfully.")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nPipeline terminated by user.")
        sys.exit(1)
