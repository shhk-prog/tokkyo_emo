#!/usr/bin/env bash
#SBATCH --job-name=v2_br_v42_gpt
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0_baserate_v4_2_gptoss_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0_baserate_v4_2_gptoss_%j.err

# Slurm 標準規約の正本: v2/configs/slurm_fairshare.yaml
# (1 task = 1 GPU, --cpus-per-task=1, --mem/--time 無指定)
# Stage V0 補助: 候補基礎率 320 応答を gpt_oss_low + rubric v4.2 (self_needed) で再採点・集計

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_check_candidate_baserate.py"
RUN_ID="${RUN_ID:-stageV0_baserate_20261210_candidates}"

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

echo "[StageV0 Baserate v4.2 gpt_oss_low] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode judge \
  --models llama31_8b qwen25_7b \
  --judge-setting gpt_oss_low \
  --rubric-version v4_2 \
  --batch-size 128 \
  --max-num-seqs 128 \
  --gpu-memory-utilization 0.90

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode summarize \
  --models llama31_8b qwen25_7b \
  --judge-setting gpt_oss_low \
  --rubric-version v4_2

echo "STAGE_V0_BASERATE_V4_2_GPTOSS_DONE RUN_ID=${RUN_ID}"
