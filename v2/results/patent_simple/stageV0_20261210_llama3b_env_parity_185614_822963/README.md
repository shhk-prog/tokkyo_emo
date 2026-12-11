# StageV0_verify_llama3b_env_parity (`stageV0_20261210_llama3b_env_parity_185614_822963`)

- **実行日時 (UTC)**: 2026-12-10T09:56:49.568310+00:00
- **目的（なぜ）**: 新仮想環境 tokkyo/v2/.venv (transformers 5.25 / torch 2.14) で Llama-3.2-3B-Instruct の 事前登録基準 ①判定一致（20/20）②候補選択一致（20/20）および ③m2_pre・F-probe⊥ 相関・最大差、attention 実装・dtype の v1 一致を検証する。
- **種別**: 本番実行
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `1e71b2ec633f...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python /mnt/nas/home/hiromi/src/emo2/tokkyo/v2/scripts/patent_simple/stageV0_verify_llama3b_env_parity.py --config /mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml --run-id stageV0_20261210_llama3b_env_parity --n-items 20 --n-cands-per-item 9 --device cuda
```

## 実行サマリ

- **model_id**: `meta-llama/Llama-3.2-3B-Instruct`
- **revision**: `0cb88a4f764b7a12671c53f0838cd831a0843b95`
- **transformers_version**: `5.25.1`
- **attention_implementation**: `sdpa (v1=sdpa, match=True)`
- **model_dtype**: `torch.bfloat16 (v1_cuda=torch.bfloat16, match=True)`
- **gpu_state**: `{'hostname': 'iag-03', 'cuda_visible_devices': '0', 'slurm_job_id': '131699', 'gpus': [{'index': 0, 'name': 'NVIDIA H100 NVL', 'total_gb': 93.09, 'free_gb': 85.99}], 'torch_version': '2.14.0+cu130', 'cuda_version': '13.0'}`
- **criterion_1_trigger_match**: `20/20 (theta2=0.9773878423951496, pass=True)`
- **criterion_2_rerank_choice_match**: `20/20 (n_cands=9, pass=True)`
- **parity_pass**: `True`
- **reference_L14_m2_pre**: `{'n': 20, 'pearson_r': 0.999829, 'spearman_rho': 0.996992, 'mae': 0.02399, 'rmse': 0.024988, 'max_abs_diff': 0.035557, 'mean_signed_diff_new_minus_v1': -0.02399}`
- **reference_F_probe_orth**: `{'n': 180, 'pearson_r': 0.999989, 'spearman_rho': 0.999916, 'mae': 0.000814, 'rmse': 0.001071, 'max_abs_diff': 0.003219, 'mean_signed_diff_new_minus_v1': 5.7e-05}`
- **hidden_vector_diagnostics**: `{'L14_min_cos': 0.999942, 'L14_max_element_abs_diff': 0.020002, 'L16_min_cos': 0.999933, 'L16_max_element_abs_diff': 0.024343}`
- **recommendation**: `事前登録基準 ①（判定 20/20 一致）および ②（候補選び直し 20/20 一致）を両方満たしたため、対象モデル処理も新環境 tokkyo/v2/.venv で実行可能。`
