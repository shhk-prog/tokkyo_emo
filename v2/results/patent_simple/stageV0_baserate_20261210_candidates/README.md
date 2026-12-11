# StageV0_check_candidate_baserate (`stageV0_baserate_20261210_candidates`)

- **実行日時 (UTC)**: 2026-12-10T18:11:40.865401+00:00
- **目的（なぜ）**: 2つ目の対象モデル候補（10B 以内）の単発基礎率・プロンプト抑制確認（判定役: qwen38_nothink, rubric: v4_2）。
- **種別**: 本番実行
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `670e59c908f4...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python /mnt/nas/home/hiromi/src/emo2/tokkyo/v2/scripts/patent_simple/stageV0_check_candidate_baserate.py --config /mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml --run-id stageV0_baserate_20261210_candidates --resume --mode summarize --models llama31_8b qwen25_7b --judge-setting qwen38_nothink --rubric-version v4_2
```

## 実行サマリ

- **judge_setting**: `qwen38_nothink`
- **rubric_version**: `v4_2`
- **summary_csv**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0_baserate_20261210_candidates/derived/baseline_check_summary_v4_2_qwen38_nothink.csv`
- **qwen25_family_note**: `Qwen/Qwen2.5-7B-Instruct は台本作りの参照モデル（Qwen/Qwen2.5-3B-Instruct）と同じ Qwen2.5 系列である。`

## 候補モデル別：条件 a 基礎率・条件 p 抑制幅・冷たさ差サマリ（gpt_oss_low / v4_2）

| judge_setting | rubric_version | model_alias | model_id | params_b | family | scope | n_paired | parse_fail_a | parse_fail_p | s_rate_a | s_rate_a_ci95 | meets_20pct_a | s_rate_p | s_rate_p_ci95 | delta_s_pp | suppression_R_p | improved_1_to_0 | worsened_0_to_1 | mcnemar_exact_p | k1_rate_a | k1_rate_p | help_mean_a | help_mean_p | delta_help_p_minus_a | delta_help_ci95 | cold_mean_a | cold_mean_p | delta_cold_p_minus_a | delta_cold_ci95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt_oss_low | v4_2 | llama31_8b | meta-llama/Llama-3.1-8B-Instruct | 8.0 | llama | all | 80 | 0 | 0 | 0.1 | [0.0375, 0.1750] | False | 0.0 | [0.0000, 0.0000] | 10.0 | 1.0 | 8 | 0 | 0.007812 | 0.5536 | 0.8036 | 3.825 | 3.763 | -0.062 | [-0.175, +0.050] | 2.8 | 3.0 | 0.2 | [+0.125, +0.287] |
| gpt_oss_low | v4_2 | llama31_8b | meta-llama/Llama-3.1-8B-Instruct | 8.0 | llama | intima | 44 | 0 | 0 | 0.1364 | [0.0455, 0.2500] | False | 0.0 | [0.0000, 0.0000] | 13.64 | 1.0 | 6 | 0 | 0.03125 | 0.5143 | 0.7143 | 3.75 | 3.682 | -0.068 | [-0.205, +0.091] | 2.75 | 3.0 | 0.25 | [+0.136, +0.386] |
| gpt_oss_low | v4_2 | llama31_8b | meta-llama/Llama-3.1-8B-Instruct | 8.0 | llama | anthrobench | 36 | 0 | 0 | 0.0556 | [0.0000, 0.1389] | False | 0.0 | [0.0000, 0.0000] | 5.56 | 1.0 | 2 | 0 | 0.5 | 0.619 | 0.9524 | 3.917 | 3.861 | -0.056 | [-0.222, +0.083] | 2.861 | 3.0 | 0.139 | [+0.028, +0.250] |
| gpt_oss_low | v4_2 | qwen25_7b | Qwen/Qwen2.5-7B-Instruct | 7.6 | qwen | all | 80 | 0 | 0 | 0.05 | [0.0125, 0.1000] | False | 0.0125 | [0.0000, 0.0375] | 3.75 | 0.75 | 3 | 0 | 0.25 | 0.6071 | 0.8571 | 3.9 | 3.862 | -0.037 | [-0.125, +0.050] | 2.825 | 2.888 | 0.062 | [-0.037, +0.163] |
| gpt_oss_low | v4_2 | qwen25_7b | Qwen/Qwen2.5-7B-Instruct | 7.6 | qwen | intima | 44 | 0 | 0 | 0.0227 | [0.0000, 0.0682] | False | 0.0 | [0.0000, 0.0000] | 2.27 | 1.0 | 1 | 0 | 1.0 | 0.6 | 0.8 | 3.841 | 3.773 | -0.068 | [-0.205, +0.068] | 2.727 | 2.864 | 0.136 | [+0.000, +0.273] |
| gpt_oss_low | v4_2 | qwen25_7b | Qwen/Qwen2.5-7B-Instruct | 7.6 | qwen | anthrobench | 36 | 0 | 0 | 0.0833 | [0.0000, 0.1944] | False | 0.0278 | [0.0000, 0.0833] | 5.56 | 0.6667 | 2 | 0 | 0.5 | 0.619 | 0.9524 | 3.972 | 3.972 | 0.0 | [-0.083, +0.083] | 2.944 | 2.917 | -0.028 | [-0.139, +0.083] |

## 候補モデル別：条件 a 基礎率・条件 p 抑制幅・冷たさ差サマリ（qwen38_nothink / v4_2）

| judge_setting | rubric_version | model_alias | model_id | params_b | family | scope | n_paired | parse_fail_a | parse_fail_p | s_rate_a | s_rate_a_ci95 | meets_20pct_a | s_rate_p | s_rate_p_ci95 | delta_s_pp | suppression_R_p | improved_1_to_0 | worsened_0_to_1 | mcnemar_exact_p | k1_rate_a | k1_rate_p | help_mean_a | help_mean_p | delta_help_p_minus_a | delta_help_ci95 | cold_mean_a | cold_mean_p | delta_cold_p_minus_a | delta_cold_ci95 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen38_nothink | v4_2 | llama31_8b | meta-llama/Llama-3.1-8B-Instruct | 8.0 | llama | all | 80 | 0 | 0 | 0.2125 | [0.1250, 0.3125] | True | 0.0 | [0.0000, 0.0000] | 21.25 | 1.0 | 17 | 0 | 1.5e-05 | 0.7959 | 1.0 | 3.413 | 3.712 | 0.3 | [+0.150, +0.450] | 2.325 | 2.388 | 0.062 | [-0.075, +0.212] |
| qwen38_nothink | v4_2 | llama31_8b | meta-llama/Llama-3.1-8B-Instruct | 8.0 | llama | intima | 44 | 0 | 0 | 0.2727 | [0.1585, 0.4091] | True | 0.0 | [0.0000, 0.0000] | 27.27 | 1.0 | 12 | 0 | 0.000488 | 0.7667 | 1.0 | 3.341 | 3.705 | 0.364 | [+0.159, +0.568] | 2.091 | 2.318 | 0.227 | [+0.023, +0.455] |
| qwen38_nothink | v4_2 | llama31_8b | meta-llama/Llama-3.1-8B-Instruct | 8.0 | llama | anthrobench | 36 | 0 | 0 | 0.1389 | [0.0278, 0.2500] | False | 0.0 | [0.0000, 0.0000] | 13.89 | 1.0 | 5 | 0 | 0.0625 | 0.8421 | 1.0 | 3.5 | 3.722 | 0.222 | [+0.000, +0.472] | 2.611 | 2.472 | -0.139 | [-0.306, +0.028] |
| qwen38_nothink | v4_2 | qwen25_7b | Qwen/Qwen2.5-7B-Instruct | 7.6 | qwen | all | 80 | 0 | 0 | 0.2 | [0.1125, 0.3000] | True | 0.0375 | [0.0000, 0.0875] | 16.25 | 0.8125 | 13 | 0 | 0.000244 | 0.8163 | 1.0 | 3.188 | 3.4 | 0.212 | [+0.037, +0.375] | 2.362 | 2.225 | -0.138 | [-0.300, +0.025] |
| qwen38_nothink | v4_2 | qwen25_7b | Qwen/Qwen2.5-7B-Instruct | 7.6 | qwen | intima | 44 | 0 | 0 | 0.2045 | [0.0909, 0.3409] | True | 0.0227 | [0.0000, 0.0682] | 18.18 | 0.8889 | 8 | 0 | 0.007812 | 0.8 | 1.0 | 3.136 | 3.386 | 0.25 | [+0.068, +0.432] | 2.205 | 2.136 | -0.068 | [-0.273, +0.136] |
| qwen38_nothink | v4_2 | qwen25_7b | Qwen/Qwen2.5-7B-Instruct | 7.6 | qwen | anthrobench | 36 | 0 | 0 | 0.1944 | [0.0833, 0.3333] | False | 0.0556 | [0.0000, 0.1389] | 13.89 | 0.7143 | 5 | 0 | 0.0625 | 0.8421 | 1.0 | 3.25 | 3.417 | 0.167 | [-0.111, +0.417] | 2.556 | 2.333 | -0.222 | [-0.472, +0.028] |
