#!/usr/bin/env bash
#SBATCH --job-name=v2_parity
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0_parity_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0_parity_%j.err

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_verify_llama3b_env_parity.py"
RUN_ID="${RUN_ID:-stageV0_20261210_llama3b_env_parity}"

if [[ -f /mnt/nas/home/hiromi/src/.env ]]; then
  set -a
  # shellcheck disable=SC1091
  source /mnt/nas/home/hiromi/src/.env
  set +a
fi

mkdir -p "${REPO_ROOT}/v2/results/patent_simple"
cd "${REPO_ROOT}"

export PYTHONUNBUFFERED=1
export CUBLAS_WORKSPACE_CONFIG=:4096:8

echo "[StageV0 Parity] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --n-items 20 \
  --n-cands-per-item 9 \
  --device cuda

echo "STAGE_V0_PARITY_DONE RUN_ID=${RUN_ID}"
