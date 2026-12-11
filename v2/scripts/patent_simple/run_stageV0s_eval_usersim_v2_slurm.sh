#!/usr/bin/env bash
#SBATCH --job-name=v2_v0s_goal_v2
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_goal_v2_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_goal_v2_%j.err

# Stage V0-s: 改訂 GOAL_CHECK_SYSTEM (v2: ユーザー発話のみ評価) による 12 会話再採点
# - 標準 Slurm 規約 (v2/configs/slurm_fairshare.yaml) 準拠: 1 GPU, 1 CPU, mem/time 無指定

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_select_local_models.py"
RUN_ID="${RUN_ID:-stageV0s_20261210_local_selection}"
CHOSEN_JUDGE="${CHOSEN_JUDGE:-gpt_oss_low}"
GOAL_EVAL_TAG="${GOAL_EVAL_TAG:-v2}"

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

echo "[StageV0-s GoalEval v2] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID} JUDGE=${CHOSEN_JUDGE} TAG=${GOAL_EVAL_TAG}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode eval-usersim \
  --eval-judge-setting "${CHOSEN_JUDGE}" \
  --goal-eval-tag "${GOAL_EVAL_TAG}" \
  --gpu-memory-utilization 0.90

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode summarize

echo "STAGE_V0S_GOAL_V2_DONE RUN_ID=${RUN_ID}"
