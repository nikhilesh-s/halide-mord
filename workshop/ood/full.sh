#!/bin/bash
#SBATCH -p all -c 12 --mem=64G -t 04:00:00 -o logs/%x_%j.out
./run.sh "$@" --nproc 12
