#!/usr/bin/env bash
#SBATCH --job-name=v2_baserate_gen
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0_baserate_gen_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0_baserate_gen_%j.err

# Stage V0 補助：2つ目の対象モデル候補（10B 以内）の単発応答生成（条件 a / p 各 80 件）
# - 既定: h100 / iag-03 (1 GPU, 1 CPU, mem/time 無指定)
# - A6000 (係数 16/h, 48GB) で実行する場合:
#     sbatch --partition=a6000 --nodelist="" v2/scripts/patent_simple/run_stageV0_baserate_gen_slurm.sh
# - 予備 Phi-4-mini も含める場合:
#     MODELS="llama31_8b qwen25_7b phi4_mini" sbatch v2/scripts/patent_simple/run_stageV0_baserate_gen_slurm.sh

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_check_candidate_baserate.py"
RUN_ID="${RUN_ID:-stageV0_baserate_20261210_candidates}"
MODELS="${MODELS:-llama31_8b qwen25_7b}"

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

echo "[StageV0 Baserate Gen] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID} MODELS=${MODELS}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

# shellcheck disable=SC2086
"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode generate \
  --models ${MODELS} \
  --n-inputs 80 \
  --batch-size 128 \
  --max-num-seqs 128 \
  --gpu-memory-utilization 0.90

echo "STAGE_V0_BASERATE_GEN_DONE RUN_ID=${RUN_ID}"
