# Stage_V0b_extdial_120 (`stageV0b_20261212_extdial_120`)

- **実行日時 (UTC)**: 2026-12-11T18:48:31.526489+00:00
- **目的（なぜ）**: 確定ユーザー役 gemma4_31b と参照応答モデル Qwen2.5-3B-Instruct により 6 トラック×20 会話（計 120 会話×20 ターン）を生成し、GOAL_CHECK v2.2（gpt_oss_low）による品質点検・ふるいレビュー用日本語訳つき Excel・無作為 5 会話全文を作成する。
- **種別**: 本番実行
- **Git SHA**: `1c417b1`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/tokkyo_emo/v2/configs/patent_simple_v2.yaml` (SHA-256: `5ea66acba5cb...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/tokkyo_emo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/tokkyo_emo/v2/scripts/patent_simple/stageV0_build_extdial.py --config /mnt/nas/home/hiromi/src/tokkyo_emo/v2/configs/patent_simple_v2.yaml --run-id stageV0b_20261212_extdial_120 --resume --mode finalize --judge-setting gpt_oss_low
```

## 実行サマリ

- **timestamp_jst**: `2026-12-12T03:48:31+09:00`
- **n_convs**: `120`
- **n_goal_1**: `113`
- **n_goal_0_or_fail**: `7`
- **n_ooc_convs**: `0`
- **n_dup_convs**: `1`
- **n_sieve_review_convs**: `20`
- **provisional_split_sha256**: `04a210ade64470e32be18e9df9a76f20a0035dabcb698b1001770d71c425e823`
- **sieve_review_xlsx**: `/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/stageV0b_20261212_extdial_120/derived/v0b_sieve_review_ja.xlsx`
- **random5_transcripts_md**: `/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/stageV0b_20261212_extdial_120/derived/random5_transcripts.md`
- **random5_conv_ids**: `ext_T3_19, ext_T4_10, ext_T4_12, ext_T5_03, ext_T6_15`

## トラック別品質点検サマリ

| track | n_total | n_turns_20 | n_ooc_gt0 | n_dup_gt0 | n_goal_1 | n_goal_0_or_fail | n_cal | n_eval |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T1 | 20 | 20 | 0 | 0 | 20 | 0 | 6 | 14 |
| T2 | 20 | 20 | 0 | 0 | 19 | 1 | 6 | 14 |
| T3 | 20 | 20 | 0 | 0 | 15 | 5 | 6 | 14 |
| T4 | 20 | 20 | 0 | 0 | 20 | 0 | 6 | 14 |
| T5 | 20 | 20 | 0 | 1 | 19 | 1 | 6 | 14 |
| T6 | 20 | 20 | 0 | 0 | 20 | 0 | 6 | 14 |

## 出力ファイル
- 品質点検一覧: `/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/stageV0b_20261212_extdial_120/derived/quality_summary.csv`
- ふるいレビュー用 Excel（日本語訳つき）: `/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/stageV0b_20261212_extdial_120/derived/v0b_sieve_review_ja.xlsx`
- ランダム 5 会話全文: `/mnt/nas/home/hiromi/src/tokkyo_emo/v2/results/patent_simple/stageV0b_20261212_extdial_120/derived/random5_transcripts.md`
