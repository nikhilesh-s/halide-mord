#!/bin/bash
#SBATCH -p all -c 24 --mem=80G -t 01:00:00 -o logs/%x_%j.out
./run.sh "$@"
