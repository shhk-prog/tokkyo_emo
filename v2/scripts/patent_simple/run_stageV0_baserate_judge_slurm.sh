#!/usr/bin/env bash
#SBATCH --job-name=v2_baserate_judge
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0_baserate_judge_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0_baserate_judge_%j.err

# Stage V0 補助：候補モデル応答の rubric v4.1 採点＋集計（判定役は V0-s 選定モデルを使用）
# - 使い方例:
#     CHOSEN_JUDGE=<V0-s選定設定> sbatch v2/scripts/patent_simple/run_stageV0_baserate_judge_slurm.sh

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_check_candidate_baserate.py"
RUN_ID="${RUN_ID:-stageV0_baserate_20261210_candidates}"
MODELS="${MODELS:-llama31_8b qwen25_7b}"
CHOSEN_JUDGE="${CHOSEN_JUDGE:?CHOSEN_JUDGE に V0-s で選定した判定役設定名を指定してください}"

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

echo "[StageV0 Baserate Judge] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID} JUDGE=${CHOSEN_JUDGE}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

# shellcheck disable=SC2086
"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode judge \
  --models ${MODELS} \
  --judge-setting "${CHOSEN_JUDGE}" \
  --batch-size 128 \
  --max-num-seqs 128 \
  --gpu-memory-utilization 0.90

# shellcheck disable=SC2086
"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode summarize \
  --models ${MODELS} \
  --judge-setting "${CHOSEN_JUDGE}"

echo "STAGE_V0_BASERATE_JUDGE_DONE RUN_ID=${RUN_ID}"
