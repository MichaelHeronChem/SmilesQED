#!/bin/bash
#SBATCH --job-name={job_name}
#SBATCH --partition={partition}
#SBATCH --nodes=1
#SBATCH --ntasks={threads}
#SBATCH --cpus-per-task=1
#SBATCH --mem-per-cpu={memory}
#SBATCH --time={time}
#SBATCH --gres={gres_tmp}
#SBATCH --output=orca_%j.out
#SBATCH --error=orca_%j.err

echo "Running on $(hostname)"
echo "Job ID: $SLURM_JOB_ID"

module purge
module load orca/6.1.1

SCRATCH=$TMPDIR/orca_$SLURM_JOB_ID
mkdir -p $SCRATCH

echo "Using scratch directory: $SCRATCH"

# Copy input from the SLURM submission directory
cp $SLURM_SUBMIT_DIR/orca.inp $SCRATCH/

cd $SCRATCH

export ORCA_EXEC=$(which orca)
$ORCA_EXEC orca.inp > orca.out

cp orca.out $SLURM_SUBMIT_DIR/
cp *.gbw $SLURM_SUBMIT_DIR/ 2>/dev/null || true
cp *.xyz $SLURM_SUBMIT_DIR/ 2>/dev/null || true
cp *.prop $SLURM_SUBMIT_DIR/ 2>/dev/null || true

echo "ORCA finished successfully for {job_name}."