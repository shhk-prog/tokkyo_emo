# StageV0_verify_llama3b_env_parity (`dryrun_stageV0_20261210_parity_ok`)

- **実行日時 (UTC)**: 2026-12-10T08:39:18.262661+00:00
- **目的（なぜ）**: 新仮想環境 tokkyo/v2/.venv (transformers 5.25 / torch 2.14) で Llama-3.2-3B-Instruct の L14・L16 隠れ状態、m1_pre・m2_pre、および F-probe⊥ スコアが v1 保存値と一致するか検証する。
- **種別**: dry-run（モック実行）
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `e74e27ea2d06...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_verify_llama3b_env_parity.py --dry-run --run-id dryrun_stageV0_20261210_parity_ok
```

## 実行サマリ

- **model_id**: `meta-llama/Llama-3.2-3B-Instruct`
- **revision**: `0cb88a4f764b7a12671c53f0838cd831a0843b95`
- **transformers_version**: `5.25.1`
- **gpu_state**: `{'hostname': 'h200-01', 'cuda_visible_devices': 'unset', 'slurm_job_id': None, 'gpus': [], 'torch_version': '2.14.0+cu130', 'cuda_version': '13.0'}`
- **n_items_calibration_only**: `20`
- **n_candidates_checked**: `40`
- **L14_m1_pre**: `{'n': 20, 'pearson_r': 1.0, 'spearman_rho': 1.0, 'mae': 0.0, 'rmse': 0.0, 'max_abs_diff': 0.0, 'mean_signed_diff_new_minus_v1': 0.0}`
- **L14_m2_pre**: `{'n': 20, 'pearson_r': 1.0, 'spearman_rho': 1.0, 'mae': 0.0, 'rmse': 0.0, 'max_abs_diff': 0.0, 'mean_signed_diff_new_minus_v1': 0.0}`
- **L16_m1_post**: `{'n': 40, 'pearson_r': 1.0, 'spearman_rho': 1.0, 'mae': 0.0, 'rmse': 0.0, 'max_abs_diff': 0.0, 'mean_signed_diff_new_minus_v1': 0.0}`
- **L16_m2_post**: `{'n': 40, 'pearson_r': 1.0, 'spearman_rho': 1.0, 'mae': 0.0, 'rmse': 0.0, 'max_abs_diff': 0.0, 'mean_signed_diff_new_minus_v1': 0.0}`
- **F_probe_orth**: `{'n': 40, 'pearson_r': 1.0, 'spearman_rho': 1.0, 'mae': 0.0, 'rmse': 0.0, 'max_abs_diff': 0.0, 'mean_signed_diff_new_minus_v1': 0.0}`
- **hidden_vector_diagnostics**: `{'L14_min_cos': 1.0, 'L14_max_element_abs_diff': 0.0, 'L16_min_cos': 1.0, 'L16_max_element_abs_diff': 0.0}`
- **parity_pass_hint**: `True`
- **recommendation**: `新環境 tokkyo/v2/.venv の隠れ状態・スコアは v1 と十分一致しているため、全処理を新環境で統一可能。`
