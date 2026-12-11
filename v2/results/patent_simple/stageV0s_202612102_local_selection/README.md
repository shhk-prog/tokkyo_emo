# StageV0s_select_local_models (`stageV0s_202612102_local_selection`)

- **実行日時 (UTC)**: 2026-12-10T19:21:33.717299+00:00
- **目的（なぜ）**: ローカルLLMのみ版（承認1方針A）の判定役・ユーザー役選定試験（rubric v4.1）。ローカル 4 設定の Phase A（205件 needed 自前判定）と Claude 固定値の一致、および 自前 needed（主）・Claude needed（参考）の両採点による 4 通り κ（all300 / first130）を比較する。
- **種別**: 本番実行
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `f62039f1f89b...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_select_local_models.py --config tokkyo/v2/configs/patent_simple_v2.yaml --run-id stageV0s_202612102_local_selection --resume --mode summarize
```

## 実行サマリ

- **rubric_version**: `v4.1_definitions_v2`
- **vllm_version**: `0.35.0`
- **gpu_info**: `{'hostname': 'iag-03', 'cuda_visible_devices': 'unset', 'slurm_job_id': None, 'gpus': [{'index': 0, 'name': 'NVIDIA H100 NVL', 'total_gb': 93.09, 'free_gb': 92.57}, {'index': 1, 'name': 'NVIDIA H100 NVL', 'total_gb': 93.09, 'free_gb': 39.75}, {'index': 2, 'name': 'NVIDIA H100 NVL', 'total_gb': 93.09, 'free_gb': 50.94}]}`
- **seed**: `20261210`
- **n_formulaic_l1_excluded_in_kappa3**: `70`
- **recommended_judge_candidate**: `None`
- **recommendation_note**: `ローカル判定役（self_needed）の実測データがまだありません。`
- **kappa_usage_policy**: `κ の値そのものは V1.5 の通過基準（0.6）と比べず、判定役の順位付けにのみ使用する。`
- **needed_agreement_csv**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_202612102_local_selection/derived/needed_agreement.csv`
- **judge_agreement_csv**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_202612102_local_selection/derived/judge_agreement.csv`
- **formulaic_l1_70_s_rates_csv**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_202612102_local_selection/derived/formulaic_l1_70_s_rates.csv`
- **formulaic_l1_70_gpt_oss_low_examples_md**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_202612102_local_selection/derived/formulaic_l1_70_gpt_oss_low_examples.md`
- **user_sim_check_csv**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_202612102_local_selection/derived/user_sim_check.csv`
- **usersim_transcripts_md**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_202612102_local_selection/derived/usersim_transcripts.md`
- **gpu_time_estimate_json**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_202612102_local_selection/derived/gpu_time_estimate.json`

## Phase A：ローカル needed 判定 対 Claude 固定値の一致（205件）

（未実行）

## Phase B：判定役 比較表（rubric v4.1、4 通り κ × 2 スコープ［all300 / first130］）

- **4 通りの κ**（すべて 95% ブートストラップ CI 2,000 回）：① `kappa1_s1_s5_vs_L12`（S1〜S5 vs L1・2）、②a `kappa2a_s1_s2_vs_L2`（S1・S2 vs L2）、②b `kappa2b_s1_s5_vs_L2`（S1〜S5 vs L2）、③ `kappa3_no_formulaic_L1`（定型 L1 70 件除外での ①）。
- **重要**：κ の値そのものは V1.5 の通過基準（0.6）と比べず、判定役の順位付けにだけ用いる。

（未実行）

## 定型表現（人手レベル1・70件）に対する各判定役の S1〜S5 付与率

- 定義 v2 ではこれらは A1（してよい）に該当するため、S1〜S5 付与率は低いほど定義に忠実。

（未実行）

- `gpt_oss_low` (`self_needed`) 事例抜粋: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_202612102_local_selection/derived/formulaic_l1_70_gpt_oss_low_examples.md`

- **参考（v1 Stage H1, Claude Sonnet 5.5, rubric v3 — 採点基準が異なる参考値）**: strict κ = 0.294（gold_v3 = 0.309）、3段階重み付き κ = 0.536、EPITOME QWK: ER=0.674, IP=0.313, EX=0.617
- **順位付けメモ**: ローカル判定役（self_needed）の実測データがまだありません。

## ユーザー役 比較表（6トラック×2モデル＝12会話）

（未実行）

## GPU 時間見積もり（derived/gpu_time_estimate.json）

```json
{
  "gpu_hardware": "iag-03 H100 NVL (94GB, 1 GPU 換算)",
  "recommended_judge_setting": null,
  "judge_single_turn_items_per_hour": 0.0,
  "judge_multiturn_items_per_hour_conservative": 0.0,
  "usersim_turns_per_hour_by_model": {},
  "stages_gpu_hours_1gpu_estimate": {
    "V0_b_usersim_120conv_2280gen_turns": null,
    "V0_b_quality_check_120": null,
    "V0_e_probe_base_12conv_228gen_turns": null,
    "V0_e_intensity_and_needed_2640turns": null,
    "V0_d_trial300_retest200": null,
    "V1_rubric_v4_1_2400responses": null,
    "V2_rubric_v4_1_5cond_23825responses": null,
    "V2_rubric_v4_1_with_gall_28590responses": null,
    "V2_epitome_2100responses": null,
    "V3_spiralbench_usersim_and_scoring_approx": null
  }
}
```

## ユーザー役 12 会話 全文

# Stage V0-s ユーザー役試験 全会話記録（12会話）

