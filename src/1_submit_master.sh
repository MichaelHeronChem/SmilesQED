#!/bin/bash
#SBATCH --job-name=MASTER_PIPE
#SBATCH --partition=shared      # Use a login or shared partition
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=1G
#SBATCH --time=72:00:00        # Make sure this covers the sum of ALL scripts

python src/0_master_script.py