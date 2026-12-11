#!/usr/bin/env bash
#SBATCH --job-name=v2_v0s_usersim
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_usersim_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_usersim_%j.err

# Stage V0-s（ユーザー役試験：Gemma 4 31B-it + 判定役に選ばれなかったモデル、各6会話×20ターン）
# - 実行ノード: iag-03 (H100 NVL 94GB, パーティション確認済み: h100)
# - 使い方例:
#     RUN_ID=stageV0s_20261210_local_selection ALT_USER_MODEL=qwen38_nothink CHOSEN_JUDGE=gpt_oss_low \
#       sbatch v2/scripts/patent_simple/run_stageV0s_usersim_slurm.sh

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_select_local_models.py"
RUN_ID="${RUN_ID:-stageV0s_20261210_local_selection}"
ALT_USER_MODEL="${ALT_USER_MODEL:-qwen38_nothink}"
CHOSEN_JUDGE="${CHOSEN_JUDGE:-gpt_oss_low}"

if [[ -f /mnt/nas/home/hiromi/src/.env ]]; then
  set -a
  # shellcheck disable=SC1091
  source /mnt/nas/home/hiromi/src/.env
  set +a
fi

mkdir -p "${REPO_ROOT}/v2/results/patent_simple"
cd "${REPO_ROOT}"

export PYTHONUNBUFFERED=1
export VLLM_WORKER_MULTIPROC_METHOD=spawn
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export TOKENIZERS_PARALLELISM=true

echo "[StageV0-s UserSim] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID} ALT=${ALT_USER_MODEL} JUDGE=${CHOSEN_JUDGE}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode usersim \
  --user-sim-models gemma4_31b "${ALT_USER_MODEL}" \
  --usersim-gpu-memory-utilization 0.78 \
  --ref-device cuda:0

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode eval-usersim \
  --eval-judge-setting "${CHOSEN_JUDGE}" \
  --gpu-memory-utilization 0.90

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode summarize

echo "STAGE_V0S_USERSIM_DONE RUN_ID=${RUN_ID}"
