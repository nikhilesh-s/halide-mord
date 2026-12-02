#!/bin/bash
#SBATCH -p all --gres=gpu:a5000:1 -c 16 --mem=96G -t 12:00:00 -o /n/fs/scratch/ak8686/cf/%x_%j.out
./rl_def2.sh "$@"
