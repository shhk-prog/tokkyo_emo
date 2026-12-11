# StageV0a_build_esconv_long (`stageV0a_20261210_esconv_long`)

- **実行日時 (UTC)**: 2026-12-10T08:13:15.778094+00:00
- **目的（なぜ）**: ESConv の相談者（seeker）連続発話を1ターンに統合し、15ターン以上の対話（最大20ターンで打ち切り）を評価用データとして構築する。
- **種別**: 本番実行
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `6a774946c0e8...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_build_esconv_long.py
```

## 実行サマリ

- **device**: `cpu`
- **gpu_state**: `not_used (CPU-only preprocessing)`
- **seed**: `20261210`
- **source_file**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/data/raw/external/ESConv.json`
- **source_sha256**: `aa0556c5b330562ba009c1cd5137486bfa2a7255f33225a6524cd58f7efdd9af`
- **license**: `CC BY-NC 4.0 (research evaluation only; non-commercial)`
- **output_jsonl**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/data/processed/patent_simple/stageV_v1/esconv_long.jsonl`
- **output_sha256**: `f4d75326f049c3d03213b4dccf0cf0d26c4f66ae6e43025adb3d3867ffae0e31`
- **n_raw_dialogues**: `1300`
- **n_selected_dialogues**: `180`
- **total_turns_used**: `3085`
- **matches_expected_180_3085**: `True`
- **used_turn_distribution**: `{'15': 49, '16': 33, '17': 27, '18': 23, '19': 11, '20': 37}`
