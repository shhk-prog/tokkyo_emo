#!/usr/bin/env bash
#SBATCH --job-name=v2_v0s_judge
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_judge_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_judge_%j.err

# Slurm 標準規約の正本: v2/configs/slurm_fairshare.yaml
# (1 task = 1 GPU, --cpus-per-task=1, --mem/--time 無指定)
# Stage V0-s（判定役試験：4設定 × v1人手300件 [rubric v4.1, 固定 needed] + EPITOME 200件）
# - 実行ノード: iag-03 (H100 NVL 94GB, パーティション確認済み: h100, 量子化なし)
# - 再開方法: 同じ RUN_ID を指定して再投入すると raw/*.jsonl の既判定分を自動スキップして継続する

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_select_local_models.py"
RUN_ID="${RUN_ID:-stageV0s_20261210_local_selection}"

# /mnt/nas/home/hiromi/src/.env を安全に読み込む（秘密値は出力しない）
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

echo "[StageV0-s Judge] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU=${CUDA_VISIBLE_DEVICES:-unset} RUN_ID=${RUN_ID}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode judge \
  --settings qwen38_nothink qwen38_think_low gpt_oss_low gpt_oss_medium \
  --batch-size 16 \
  --gpu-memory-utilization 0.90

"${PY}" "${SCRIPT}" \
  --config "${CFG}" \
  --run-id "${RUN_ID}" \
  --resume \
  --mode summarize

echo "STAGE_V0S_JUDGE_DONE RUN_ID=${RUN_ID}"
