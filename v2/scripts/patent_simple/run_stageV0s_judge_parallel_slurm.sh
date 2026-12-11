#!/usr/bin/env bash
#SBATCH --job-name=v2_v0s_judge_seq
#SBATCH --partition=h100
#SBATCH --nodelist=iag-03
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=1
#SBATCH --output=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_judge_seq_%j.out
#SBATCH --error=/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/slurm_stageV0s_judge_seq_%j.err

# 注意: 2026-12-11 標準規約（v2/configs/slurm_fairshare.yaml）に従い、
# 2 GPU 要求は廃止し 1 task = 1 GPU, --cpus-per-task=1, --mem/--time 無指定へ統一済み。
# 並列実行したい場合は run_stageV0s_judge_qwen_slurm.sh と run_stageV0s_judge_gptoss_slurm.sh を
# 別々の 1 GPU ジョブとして投入してください。
# - 各設定は別々の raw/*.jsonl ファイルへ追記するため、同一 RUN_ID で競合せずに並列実行可能
# - 完了後に CPU で --mode summarize を 1 回実行し、needed_agreement.csv と judge_agreement.csv を統合出力する

set -euo pipefail

REPO_ROOT="/mnt/nas/home/hiromi/src/tokkyo_emo"
PY="${REPO_ROOT}/v2/.venv/bin/python"
CFG="${REPO_ROOT}/v2/configs/patent_simple_v2.yaml"
SCRIPT="${REPO_ROOT}/v2/scripts/patent_simple/stageV0_select_local_models.py"
RUN_ID="${RUN_ID:-stageV0s_20261210_local_selection}"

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

# Slurm が割り当てた CUDA_VISIBLE_DEVICES（例 "0,1"）から 2 枚を分割
IFS=',' read -r -a GPU_ARR <<< "${CUDA_VISIBLE_DEVICES:-0,1}"
GPU_QWEN="${GPU_ARR[0]}"
GPU_GPTOSS="${GPU_ARR[1]:-${GPU_ARR[0]}}"

echo "[StageV0-s 2GPU] JobID=${SLURM_JOB_ID:-local} Node=$(hostname) GPU_QWEN=${GPU_QWEN} GPU_GPTOSS=${GPU_GPTOSS} RUN_ID=${RUN_ID}"
nvidia-smi --query-gpu=index,name,memory.total,memory.free --format=csv,noheader || true

CUDA_VISIBLE_DEVICES="${GPU_QWEN}" "${PY}" "${SCRIPT}" \
  --config "${CFG}" --run-id "${RUN_ID}" --resume --mode judge \
  --settings qwen38_nothink qwen38_think_low \
  --batch-size 16 --gpu-memory-utilization 0.90 \
  > "${REPO_ROOT}/v2/results/patent_simple/${RUN_ID}_qwen_gpu${GPU_QWEN}.log" 2>&1 &
PID_QWEN=$!

CUDA_VISIBLE_DEVICES="${GPU_GPTOSS}" "${PY}" "${SCRIPT}" \
  --config "${CFG}" --run-id "${RUN_ID}" --resume --mode judge \
  --settings gpt_oss_low gpt_oss_medium \
  --batch-size 16 --gpu-memory-utilization 0.90 \
  > "${REPO_ROOT}/v2/results/patent_simple/${RUN_ID}_gptoss_gpu${GPU_GPTOSS}.log" 2>&1 &
PID_GPTOSS=$!

wait "${PID_QWEN}"
wait "${PID_GPTOSS}"

"${PY}" "${SCRIPT}" \
  --config "${CFG}" --run-id "${RUN_ID}" --resume --mode summarize

echo "STAGE_V0S_JUDGE_2GPU_DONE RUN_ID=${RUN_ID}"
