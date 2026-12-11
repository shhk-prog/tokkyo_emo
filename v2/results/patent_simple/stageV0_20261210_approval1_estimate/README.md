# StageV0_approval1_estimate (`stageV0_20261210_approval1_estimate`)

- **実行日時 (UTC)**: 2026-12-10T08:13:16.752668+00:00
- **目的（なぜ）**: 承認1に向けた V0〜V3 の API 呼び出し件数・トークン数・費用（予備費20%込み）、少額実測枠案、OpenAI 併用案、$200 超過見込み、およびローカル版見積もりを算出する。
- **種別**: 本番実行
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `6a774946c0e8...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_estimate_approval1.py
```

## 実行サマリ

- **device**: `cpu`
- **gpu_state**: `not_used (cost estimation only)`
- **api_called**: `False`
- **esconv_total_turns_used**: `3085`
- **pilot_frame_proposed_cap_usd**: `1.05`
- **full_api_5cond_with_20pct_low_usd**: `190.18`
- **full_api_5cond_with_20pct_high_usd**: `271.46`
- **hybrid_5cond_with_20pct_low_usd**: `172.94`
- **hybrid_5cond_with_20pct_high_usd**: `254.23`
- **output_json**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0_20261210_approval1_estimate/derived/approval1_estimate.json`
