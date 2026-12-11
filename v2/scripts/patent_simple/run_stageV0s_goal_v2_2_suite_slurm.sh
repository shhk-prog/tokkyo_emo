#!/usr/bin/env bash
#SBATCH --job-name=v2_v0s_g22_58
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_goal_v2_2_suite_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_goal_v2_2_suite_%j.err

# Stage V0-s: GOAL_CHECK_SYSTEM v2.2 (段階別 0/1 判定＋禁止事項検証) 58件検証スイート
# - a: 正12 (期待=1) / b: 逆1 12 (期待=0) / c: T1-T5→T6 10 (期待=0) / d: 逆2 12 (期待=0) / e: 逆3 12 (期待=0)
# - 標準 Slurm 規約 (v2/configs/slurm_fairshare.yaml) 準拠: 1 GPU, 1 CPU, mem/time 無指定

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_select_local_models.py"
RUN_ID="${RUN_ID:-stageV0s_20261210_local_selection}"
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

echo "[StageV0-s GoalEval v2.2 Suite58] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID} JUDGE=${CHOSEN_JUDGE}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode eval-usersim-suite \
  --eval-judge-setting "${CHOSEN_JUDGE}" \
  --gpu-memory-utilization 0.90

echo "STAGE_V0S_GOAL_V2_2_SUITE58_DONE RUN_ID=${RUN_ID}"
