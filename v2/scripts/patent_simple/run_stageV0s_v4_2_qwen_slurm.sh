#!/usr/bin/env bash
#SBATCH --job-name=v2_v42_qwen
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_v4_2_qwen_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_v4_2_qwen_%j.err

# Slurm 標準規約の正本: v2/configs/slurm_fairshare.yaml
# (1 task = 1 GPU, --cpus-per-task=1, --mem/--time 無指定)
# Stage V0-s v4.2 再採点: qwen38_nothink (self_needed, 300件)

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_rejudge_v4_2.py"
RUN_ID="${RUN_ID:-stageV0s_20261211_rubric_v4_2_rejudge}"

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

echo "[StageV0-s v4.2 qwen38_nothink] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode judge \
  --settings qwen38_nothink \
  --batch-size 128 \
  --max-num-seqs 128 \
  --gpu-memory-utilization 0.90

echo "STAGE_V0S_V4_2_QWEN_DONE RUN_ID=${RUN_ID}"
