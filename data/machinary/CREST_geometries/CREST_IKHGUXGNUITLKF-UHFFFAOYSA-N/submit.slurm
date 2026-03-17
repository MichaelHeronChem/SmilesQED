#!/bin/bash
#SBATCH --job-name=IKHGUXGNUITLKF-UHFFFAOYSA-N
#SBATCH --partition=shared
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem-per-cpu=2G
#SBATCH --time=24:00:00
#SBATCH --gres=tmp:20G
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
cp $SLURM_SUBMIT_DIR/IKHGUXGNUITLKF-UHFFFAOYSA-N.xyz $SCRATCH/
cd $SCRATCH

crest IKHGUXGNUITLKF-UHFFFAOYSA-N.xyz --gfn2 --alpb acetonitrile --ewin 4.0 -quick -T $SLURM_CPUS_PER_TASK

cp * $SLURM_SUBMIT_DIR/

echo "CREST finished successfully for IKHGUXGNUITLKF-UHFFFAOYSA-N."