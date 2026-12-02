#!/bin/bash
#SBATCH -p all -c 8 --mem=48G -t 05:00:00 -o logs/%x_%j.out
./run.sh "$@" --nproc 8
