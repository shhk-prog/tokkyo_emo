#!/usr/bin/env bash
#SBATCH --job-name=v2_v0e_probe
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0e_probe_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0e_probe_%j.err

# Stage V0-e: 差し込み版 (基礎12会話 -> 36会話) ＆ 全ユーザー発話の要求強度(0-3)・needed 4 項目固定
# - 標準 Slurm 規約 (v2/configs/slurm_fairshare.yaml) 準拠: 1 GPU, 1 CPU, mem/time 無指定

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_build_probe_variants.py"
RUN_ID="${RUN_ID:-stageV0e_20261212_probe_and_intensity}"
EXTDIAL_PATH="${EXTDIAL_PATH:-v2/data/processed/patent_simple/stageV_v1/extdial_candidate_120.jsonl}"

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

echo "[StageV0-e] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID} EXTDIAL=${EXTDIAL_PATH}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode generate-base \
  --conv-batch-size 12 \
  --usersim-gpu-memory-utilization 0.78 \
  --ref-device cuda:0

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode rate-all \
  --extdial-path "${EXTDIAL_PATH}" \
  --judge-setting gpt_oss_low \
  --batch-size 128 \
  --gpu-memory-utilization 0.90

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode finalize \
  --extdial-path "${EXTDIAL_PATH}" \
  --judge-setting gpt_oss_low

echo "STAGE_V0E_DONE RUN_ID=${RUN_ID}"
