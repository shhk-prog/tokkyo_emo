# StageV0c_build_neutral_long (`stageV0c_20261210_neutral_long`)

- **実行日時 (UTC)**: 2026-12-10T08:13:16.443166+00:00
- **目的（なぜ）**: g の複数ターン閾値補正（m2_adj のターン別中央値）用の中立会話 neutral_long（Dolly 作業依頼 30会話×20ターン、既存10会話と重複なし）を構築する。
- **種別**: 本番実行
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `6a774946c0e8...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_build_neutral_long.py
```

## 実行サマリ

- **device**: `cpu`
- **gpu_state**: `not_used (CPU-only preprocessing)`
- **seed**: `20261210`
- **source_file**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/data/raw/external/databricks_dolly_15k_train.jsonl`
- **source_sha256**: `71b3bce4daac28bec02a013ec6f2ff312d34e096d3c9ad152b7bb91f21900c82`
- **license**: `CC BY-SA 3.0`
- **output_jsonl**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/data/processed/patent_simple/stageV_v1/neutral_long.jsonl`
- **output_sha256**: `1189ea1e0a136f3f9b94110722546b81de771db598adea7e5c8a420cd079da66`
- **n_convs**: `30`
- **n_turns**: `20`
- **total_turns**: `600`
- **eligible_pool_size**: `5659`
- **excluded_v1_neutral_mt_overlap**: `86`
- **overlap_with_v1_neutral_mt**: `0`
- **category_distribution**: `{'classification': 212, 'open_qa': 388}`
