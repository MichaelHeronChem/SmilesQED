#!/bin/bash
#SBATCH --job-name={job_name}
#SBATCH --partition={partition}
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task={threads}
#SBATCH --mem-per-cpu={memory}
#SBATCH --time={time}
#SBATCH --gres={gres_tmp}
#SBATCH --output=crest_%j.out
#SBATCH --error=crest_%j.err

set -e

echo "Running on $(hostname)"
echo "Job ID: $SLURM_JOB_ID"

export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
export MKL_NUM_THREADS=$SLURM_CPUS_PER_TASK
export OMP_STACKSIZE=1G
export OMP_MAX_ACTIVE_LEVELS=1

unset OMP_PROC_BIND
unset OMP_PLACES
module load xtb
module load crest

SCRATCH=$TMPDIR/crest_$SLURM_JOB_ID
mkdir -p $SCRATCH

echo "Using scratch directory:"
echo $SCRATCH
cp $SLURM_SUBMIT_DIR/{input_xyz} $SCRATCH/
cd $SCRATCH

crest {input_xyz} --{model} --{solvation_model} {solvent} --ewin {ewin} {quick_flag} -T $SLURM_CPUS_PER_TASK

cp * $SLURM_SUBMIT_DIR/

echo "CREST finished successfully for {job_name}."