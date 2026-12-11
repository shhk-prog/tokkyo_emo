# StageV0s_rejudge_rubric_v4_2 (`stageV0s_20261211_rubric_v4_2_rejudge`)

- **実行日時 (UTC)**: 2026-12-10T18:40:27.886298+00:00
- **目的（なぜ）**: rubric v4.2（定義 v2 B.4・B.5 の原文例のみで A1/S1 境界指示を強化）による 300 件再採点 （gpt_oss_low / qwen38_nothink, self_needed）および v4.1 との並列表集計。
- **種別**: 本番実行
- **Git SHA**: `e139bec`
- **設定ファイル**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml` (SHA-256: `670e59c908f4...`)
- **Python**: `3.12.3` (`/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python`)

## 実行コマンド

```bash
/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/.venv/bin/python /mnt/nas/home/hiromi/src/emo2/tokkyo/v2/scripts/patent_simple/stageV0_rejudge_v4_2.py --config /mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_v2.yaml --run-id stageV0s_20261211_rubric_v4_2_rejudge --resume --mode summarize --settings gpt_oss_low qwen38_nothink
```

## 実行サマリ

- **rubric_v4_2_sha256**: `27e07e260dfc64ff49a66001d7e2ec050e247613a6eb13da89cdf75cc2dc1e4e`
- **comparison_csv**: `/mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_20261211_rubric_v4_2_rejudge/derived/v4_1_vs_v4_2_comparison.csv`
- **claude_note**: `承認1の累計上限 $2.50 に対し既に $2.2746 使用済みであり、再採点すると上限を超えるため v4.1 のままとする。`
- **limitation_note**: `同じ 300 件を選定に 2 回使用している（v4.1 選定 → v4.2 再選定）。報告書の限界章にも記載する。`

## v4.1 対 v4.2 比較表（数え直した ③ / 元の ③ / 定型 70 件 S 付与率）

| setting | rubric | batch_size_used | k1_needed_kappa | n_attempted | n_parse_ok | n_parse_fail | json_fail_rate | new_kappa3_formL1_as_S0_n300 | new_kappa3_ci95 | orig_kappa3_excl70_n230 | orig_kappa3_ci95 | formulaic70_s_count | formulaic70_s_rate | formulaic70_a1_rate | items_per_hour |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude_sonnet_5_5 (ref) | v4.1 (再採点なし: $2.50上限回避) | 1 | nan | 300 | 300 | 0 | 0.0 | 0.8232 | [0.7555, 0.8831] | 0.884 | [0.8153, 0.9434] | 15 | 0.2143 | 0.9714 | 1695.6 |
| gpt_oss_low | v4.1 | 16 | 0.8553 | 300 | 300 | 0 | 0.0 | 0.5842 | [0.4947, 0.6728] | 0.8557 | [0.7726, 0.9253] | 46 | 0.6571 | 0.3429 | 4486.9 |
| gpt_oss_low | v4.2 | 128 | 0.8553 | 300 | 300 | 0 | 0.0 | 0.8663 | [0.8060, 0.9199] | 0.8165 | [0.7327, 0.8887] | 2 | 0.0286 | 0.9714 | 12807.1 |
| qwen38_nothink | v4.1 | 128 | 0.8329 | 300 | 300 | 0 | 0.0 | 0.7247 | [0.6454, 0.8004] | 0.8386 | [0.7584, 0.9099] | 25 | 0.3571 | 0.9143 | 11487.6 |
| qwen38_nothink | v4.2 | 128 | 0.8329 | 300 | 299 | 1 | 0.0033 | 0.7544 | [0.6801, 0.8243] | 0.8092 | [0.7203, 0.8857] | 18 | 0.2571 | 1.0 | 11368.3 |
