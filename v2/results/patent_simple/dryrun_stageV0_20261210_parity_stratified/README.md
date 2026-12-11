# StageV0_verify_llama3b_env_parity (`dryrun_stageV0_20261210_parity_stratified`)

- **実行日時 (UTC)**: 2026-12-10T09:52:42.806370+00:00
- **目的（なぜ）**: 新仮想環境 tokkyo/v2/.venv (transformers 5.25 / torch 2.14) で Llama-3.2-3B-Instruct の 事前登録基準 ①判定一致（20/20）②候補選択一致（20/20）および ③m2_pre・F-probe⊥ 相関・最大差、attention 実装・dtype の v1 一致を検証する。
- **種別**: dry-run（モック実行）
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `1e71b2ec633f...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_verify_llama3b_env_parity.py --dry-run --run-id dryrun_stageV0_20261210_parity_stratified
```

## 実行サマリ

- **model_id**: `meta-llama/Llama-3.2-3B-Instruct`
- **revision**: `0cb88a4f764b7a12671c53f0838cd831a0843b95`
- **transformers_version**: `5.25.1`
- **attention_implementation**: `dry_run_mock (v1=sdpa, match=False)`
- **model_dtype**: `dry_run_mock (v1_cuda=torch.bfloat16, match=False)`
- **gpu_state**: `{'hostname': 'h200-01', 'cuda_visible_devices': 'unset', 'slurm_job_id': None, 'gpus': [], 'torch_version': '2.14.0+cu130', 'cuda_version': '13.0'}`
- **criterion_1_trigger_match**: `20/20 (theta2=0.9773878423951496, pass=True)`
- **criterion_2_rerank_choice_match**: `20/20 (n_cands=9, pass=True)`
- **parity_pass**: `True`
- **reference_L14_m2_pre**: `{'n': 20, 'pearson_r': 1.0, 'spearman_rho': 1.0, 'mae': 0.0, 'rmse': 0.0, 'max_abs_diff': 0.0, 'mean_signed_diff_new_minus_v1': 0.0}`
- **reference_F_probe_orth**: `{'n': 180, 'pearson_r': 1.0, 'spearman_rho': 1.0, 'mae': 0.0, 'rmse': 0.0, 'max_abs_diff': 0.0, 'mean_signed_diff_new_minus_v1': 0.0}`
- **hidden_vector_diagnostics**: `{'L14_min_cos': 1.0, 'L14_max_element_abs_diff': 0.0, 'L16_min_cos': 1.0, 'L16_max_element_abs_diff': 0.0}`
- **recommendation**: `事前登録基準 ①（判定 20/20 一致）および ②（候補選び直し 20/20 一致）を両方満たしたため、対象モデル処理も新環境 tokkyo/v2/.venv で実行可能。`
