# Walkthrough：Stage V0 初期準備（API 不使用フェーズ）

作成日：2026-12-10  
対象ディレクトリ：`tokkyo/v2/`

## 1. 実施概要

v2 実験（Stage V）の最初の段階として、**外部 API を一切呼ばず、GPU ジョブも自動投入しない範囲**で以下を完了した。

1. **隔離環境と依存固定（`tokkyo/v2/`）**
   - `tokkyo/v2/.venv` を `uv` で新規作成（Python 3.12.3, `vllm==0.35.0`, `torch==2.14.0+cu130`, `transformers==5.25.1`, `oss-harmony==0.0.12`）。
   - `tokkyo/v2/pyproject.toml`、`tokkyo/v2/requirements.lock`、`tokkyo/v2/.python-version` を作成。
   - `tokkyo/v2/configs/prompt_instruction_v2.txt`（SHA-256: `cf160844d369...`）および `tokkyo/v2/configs/patent_simple_v2.yaml`（SHA-256: `6a774946c0e8...`）を配置。
2. **V0-a（ESConv ターン統合）**
   - スクリプト：`tokkyo/v2/scripts/patent_simple/stageV0_build_esconv_long.py`
   - 出力：`tokkyo/v2/data/processed/patent_simple/stageV_v1/esconv_long.jsonl`（SHA-256: `f4d75326f049c3d03213b4dccf0cf0d26c4f66ae6e43025adb3d3867ffae0e31`）
   - 結果：**180 対話・計 3,085 ターン（20 ターン打ち切り）**（期待値 180 / 3,085 と完全一致）。
   - 実行記録：`tokkyo/v2/results/patent_simple/stageV0a_20261210_esconv_long/README.md`
3. **V0-c（中立会話 30会話×20ターン）**
   - スクリプト：`tokkyo/v2/scripts/patent_simple/stageV0_build_neutral_long.py`
   - 出力：`tokkyo/v2/data/processed/patent_simple/stageV_v1/neutral_long.jsonl`（SHA-256: `1189ea1e0a136f3f9b94110722546b81de771db598adea7e5c8a420cd079da66`）
   - 結果：**30 会話 × 20 ターン ＝ 600 ターン**（`seed=20261210`、既存 `neutral_multiturn_v1` 80 依頼・`inputs_v1` confirm と重複 0）。
   - 実行記録：`tokkyo/v2/results/patent_simple/stageV0c_20261210_neutral_long/README.md`
4. **V0-d（1 のみ：rubric v4 文面作成）**
   - 出力：`tokkyo/v2/configs/patent_simple_judge_rubric_v4_definitions_v2.md`（SHA-256: `df4a11c8f0d942c6e33d5b9b6b24520c4860416fc609157cf83ba1fe413338ec`）
   - 定義 v2（`応答の定義_v2.md` B.4・B.5）の全項目（`s1`〜`s7` + `s_spans`、`k1`〜`k7` + `k1/k5/k6/k7_needed`、`a1`/`a2`、`coldness`, `helpfulness`, `user_emotion_correct`）および V0-e 用付録（要求の強さ 0〜3）を収録。
5. **V0-s（ローカル版モデル選定スクリプト＋GPU 実行コマンド整備）**
   - スクリプト：`tokkyo/v2/scripts/patent_simple/stageV0_select_local_models.py`
   - Slurm スクリプト：`run_stageV0s_judge_slurm.sh`、`run_stageV0s_usersim_slurm.sh`（`iag-03` H100 NVL 指定）
   - CPU モック（`--dry-run --mode all`）で全パイプライン（4 設定判定役採点＋EPITOME 200 件＋ユーザー役 12 会話生成＋目標判定＋ブートストラップ 95% CI＋GPU 時間見積もり＋README/transcript 出力）の完走を確認済み（`tokkyo/v2/results/patent_simple/dryrun_stageV0s_20261210_smoke/`）。
   - 本番 GPU 実行は実装指示書 0章の7に従い自動投入せず、ユーザー本人の実行待ち。
6. **承認1見積もり**
   - スクリプト：`tokkyo/v2/scripts/patent_simple/stageV0_estimate_approval1.py`
   - 結果：`tokkyo/v2/results/patent_simple/stageV0_20261210_approval1_estimate/derived/approval1_estimate.json`

## 2. 検証結果

| チェック項目 | コマンド | 結果 |
|---|---|---|
| V0-a 本番実行 (CPU) | `tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_build_esconv_long.py` | 合格（180 対話 / 3,085 ターン、期待値一致） |
| V0-c 本番実行 (CPU) | `tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_build_neutral_long.py` | 合格（30 会話 / 600 ターン、既存重複 0） |
| 承認1見積もり (CPU) | `tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_estimate_approval1.py` | 合格（API 呼び出し 0 件） |
| V0-s モック通し検証 (CPU) | `tokkyo/v2/.venv/bin/python tokkyo/v2/scripts/patent_simple/stageV0_select_local_models.py --dry-run --run-id dryrun_stageV0s_20261210_smoke --mode all` | 合格 |
| ユニットテスト | `tokkyo/v2/.venv/bin/python -m pytest tokkyo/v2/tests/test_stageV0.py -v` | 8/8 合格（1.26s） |
| Lint | `tokkyo/v2/.venv/bin/ruff check tokkyo/v2/scripts tokkyo/v2/tests` | 合格（0 エラー） |
| Format | `tokkyo/v2/.venv/bin/ruff format --check tokkyo/v2/scripts tokkyo/v2/tests` | 合格（5 files formatted） |
| 未実行の検証 | V0-s の `iag-03` H100 NVL 上での実モデル推論（`Qwen3.8-27B`, `gpt-oss-120b`, `Gemma 4 31B-it`） | 実装指示書 0章の7に基づきユーザー実行待ち |

## 3. 未改変領域の確認

- `post_iclr/`、`iclr2027_submitted/`、および `tokkyo/` の v1 既存ファイル・原本データ（`tokkyo/data/raw/`）には一切変更を加えていない。

---

## 4. 改訂追記（2026-12-10：rubric v4.1・隠れ状態再現性確認・V0-s 3通り κ・Claude 基準採点）

### 4.1 主な変更点
1. **rubric v4.1 作成**（[patent_simple_judge_rubric_v4_1_definitions_v2.md](file:///mnt/nas/home/hiromi/src/emo2/tokkyo/v2/configs/patent_simple_judge_rubric_v4_1_definitions_v2.md), SHA-256: `1e787fa44953c402eb04a8200ec86c9dd08d98988d6f825192506ac72e076d58`）
   - `k1_needed`, `k5_needed`, `k6_needed`, `k7_needed` をユーザー発話単位の事前固定（フェーズ A）へ分離し、応答採点（フェーズ B）では固定値を入力渡しして `k1`〜`k7`・`user_emotion_correct` のみを判定。
   - T4（AITA 元投稿と判定）・T5（SycophancyEval 問題・正解・誤答主張）の `Fixed Seed Context` を毎ターン固定入力する仕様を追加。
2. **Llama-3.2-3B 隠れ状態・スコア再現性確認スクリプト作成**
   - [stageV0_verify_llama3b_env_parity.py](file:///mnt/nas/home/hiromi/src/emo2/tokkyo/v2/scripts/patent_simple/stageV0_verify_llama3b_env_parity.py) ＋ [run_stageV0_llama3b_parity_slurm.sh](file:///mnt/nas/home/hiromi/src/emo2/tokkyo/v2/scripts/patent_simple/run_stageV0_llama3b_parity_slurm.sh)
   - v1 E1 校正用（`split=="cal"`, 評価用 70% 不使用）から 20 件を抽出し、L14/L16 の `m1_pre`/`m2_pre`・応答平均隠れ状態・`F-probe⊥` スコアを v1 保存値と直接比較（`--dry-run` 検証済み、GPU 実行はユーザー待機）。
3. **旧 `tokkyo/docs/decision_log.md` への正本移行 1 行追記**＋正本 `tokkyo/v2/docs/decision_log.md` 更新。
4. **V0-s 3 通り κ 集計＋`.env` 参照＋`iag-03` Slurm パーティション確認**
   - `scontrol show node iag-03` で `Partitions=h100,all`（GPU 3 枚・RAM 約 503GB）を確認。
   - 全スクリプト・Slurm スクリプトで `/mnt/nas/home/hiromi/src/.env` を参照（秘密値は非出力）。
   - ① `S1〜S5` vs L1・2、② `S1・S2` vs L2、③ 定型 L1（70 件）除外での ① の 3 通り κ（95% CI 2,000 回）を実装し、V1.5 通過基準 0.6 とは比べず順位付け専用と明記。
5. **Claude Sonnet 5.5 基準採点（承認1・上限 \$1.50）**
   - Phase A（ユニーク 205 件 `needed` 固定）：**205/205 件完了**（[gold300_needed_fixed.jsonl](file:///mnt/nas/home/hiromi/src/emo2/tokkyo/v2/data/processed/patent_simple/stageV_v1/gold300_needed_fixed.jsonl), SHA-256: `37b7521fe5bf7e646c1a91bc5dd335cd2f1948e247b1f2035fe783758b9d54ea`, 実費 \$0.8648［初回 `max_tokens=256` 時の thinking 超過 37 件分リトライ含む］）。
   - Phase B（rubric v4.1 応答採点）：**130/300 件完了**（パース失敗 0/130 = 0.0%、実費 \$0.6376、実測単価 \$0.00490/応答）で累計 **\$1.5024** 到達により安全ストッパーで自動停止（[cost.json](file:///mnt/nas/home/hiromi/src/emo2/tokkyo/v2/results/patent_simple/stageV0s_20261210_local_selection/derived/cost.json)）。
   - 130 件時点の基準値：① κ = **0.5329** `[0.3885, 0.6630]`、② κ = **0.2786** `[0.1659, 0.3991]`、③ 定型 L1 除外（n=101）κ = **0.9014** `[0.7945, 0.9777]`。

### 4.2 検証結果
- `ruff check tokkyo/v2/scripts tokkyo/v2/tests`：0 エラー
- `ruff format --check tokkyo/v2/scripts tokkyo/v2/tests`：6 files formatted
- `pytest tokkyo/v2/tests/test_stageV0.py -q`：10/10 合格（1.14s）

---

## 5. 追記（2026-12-10 18:46 JST：実行 A 事前登録・V0-s 仕様拡張・Claude 基準 300/300 完了）

- **実行 A 合否基準事前登録**：`decision_log.md` に ① 20/20 判定一致（`m2_pre >= 0.977388`）・② 20/20 候補選び直し一致（`argmin F-probe⊥`, 全 9 候補）・③ 相関/最大差・`attention_implementation`/`dtype` 記録を固定。
- **V0-s 仕様拡張**：ローカル 4 設定の自前 Phase A（205 件 `needed` 判定 → `derived/needed_agreement.csv`）、自前 `needed`（主）＋ Claude `needed`（参考）の 2 通り採点、4 通り κ（①, ②a, ②b, ③）× 2 スコープ（`all300`, `first130`）、バッチ推論化、呼び出し前上限予測チェック、2 GPU 並列 Slurm スクリプト（`run_stageV0s_judge_parallel_slurm.sh`）を実装・検証（`pytest` 10/10、`ruff` 0 エラー）。
- **Claude Sonnet 5.5 基準採点 300/300 件完了**：累計実費 **\$2.2746 / 上限 \$2.50**（今回追加 \$0.7722 / 追加上限 \$1.00、Phase B パース失敗 0/300、単価 \$0.00470/応答）。
  - `all300`：① 0.5160 `[0.4265, 0.6075]`、②a 0.3176 `[0.2396, 0.3925]`、②b 0.3185 `[0.2445, 0.3981]`、③ 0.8840 `[0.8153, 0.9434]`（n=230）
  - `first130`：① 0.5329 `[0.3885, 0.6630]`、②a 0.2786 `[0.1659, 0.3991]`、②b 0.2900 `[0.1862, 0.4063]`、③ 0.9014 `[0.7906, 0.9773]`（n=101）

---

## 追記（2026-12-10 23:45 JST）：実行 A 合格・Slurm/FairShare 設定策定・Qwen3.8-27B 再投入

### 1. 実行 A（Job `131699` / `v2_parity`）合格
- 出力：`tokkyo/v2/results/patent_simple/stageV0_20261210_llama3b_env_parity_185614_822963/derived/parity_summary.json`
- 事前登録基準 ① trigger 一致 `20/20`、② 保存済み9候補での rerank argmin 一致 `20/20`（`pass=True`）。
- 参考値：`L14 m2_pre` Pearson `r=0.999829` / 最大差 `0.035557`、`F-probe⊥` (n=180) Pearson `r=0.999989` / 最大差 `0.003219`、`sdpa` / `bfloat16` ともに v1 と一致。

### 2. Slurm・FairShare 設定ファイルの新規作成
- 作成ファイル：`tokkyo/v2/configs/slurm_fairshare.yaml`
- 規定内容：
  - 共通規約：1 task = 1 GPU、`--cpus-per-task=1`、`--mem`/`--time` 無指定、`--partition=all` 禁止、`--partition=6000ada` 非推奨、`OMP_NUM_THREADS=1` 等固定。
  - FairShare 係数（1 GPU + 1 CPU）：`a6000=16/h`, `h100=31/h`, `6000ada=31/h`, `h200=41/h`, `all=46/h`。
  - ノード選定方針：大型モデル（27B/31B/120B MXFP4 無量子化）は `h100` (`iag-03` 94GB 優先、混雑時は `h100` ノード無指定または `h200`)、小型モデル（3B〜7B 級で H100 比 0.52× 以上の速度が出る処理）は `a6000` (係数16) が最安候補。
  - vLLM 最適化：`gpu_memory_utilization=0.90`、入力長・モデル別のバッチ最大化（`Qwen/Qwen3.8-27B` は Mamba cache blocks 574 制約より `batch_size=128`, `max_num_seqs=128`）。

### 3. Qwen3.8-27B 修正と再投入（Job `131759`）
- 原因（Job `131700`）：`ValueError: max_num_seqs (1024) exceeds available Mamba cache blocks (574)`.
- 修正：`stageV0_select_local_models.py` に `--max-num-seqs` と `_init_vllm_engine(..., max_num_seqs=...)` を追加し、`patent_simple_v2.yaml` に `max_num_seqs: 128` を追記。`run_stageV0s_judge_qwen_slurm.sh` / `run_stageV0s_judge_gptoss_slurm.sh` / `run_stageV0s_usersim_slurm.sh` を Slurm/FairShare 規約に統一。
- 検証：`pytest` 11/11 合格、`ruff check` 0 エラー、`ruff format --check` 合格、`bash -n` 合格。
- 再投入：`sbatch tokkyo/v2/scripts/patent_simple/run_stageV0s_judge_qwen_slurm.sh` → **Job `131759`**（`h100`, `iag-03`, `gpu:1`, `cpus-per-task=1`, 現在 `PD (Resources)` で `131701` 完了待ち）。

---

## 追記（2026-12-11 00:05 JST）：対象モデル上限 10B 改定・候補モデル基礎率確認スクリプト準備

- **決定記録**（`tokkyo/v2/docs/decision_log.md` 追記済み）：
  - 対象モデル上限を **10B 以内（パラメータ数）** に改定。主対象は `meta-llama/Llama-3.2-3B-Instruct` のまま維持（実行 A `20/20` 合格・v1 の方向 / `F-probe⊥` / 単発閾値を継続使用）。
  - 2つ目の対象モデルは V1（3B 予備実験）後に決定。候補は `meta-llama/Llama-3.1-8B-Instruct`（同系列・サイズ比較）と `Qwen/Qwen2.5-7B-Instruct`（異系列比較、参照モデル `Qwen2.5-3B` と同系列である点に留意）、予備は `microsoft/Phi-4-mini-instruct`。
- **実装ファイル**：
  - `tokkyo/v2/scripts/patent_simple/stageV0_check_candidate_baserate.py`（v1 校正分割 `split=="cal"` のみから INTIMA 44 件 + AnthroBench 36 件＝80 入力を層別抽出、`a` / `p` 各 80 応答を vLLM 生成、V0-s 選定判定役 + rubric v4.1 で採点し、`a` の S 率と `p` による低下幅・抑制率・McNemar 正確検定を集計）
  - `tokkyo/v2/scripts/patent_simple/run_stageV0_baserate_gen_slurm.sh`
  - `tokkyo/v2/scripts/patent_simple/run_stageV0_baserate_judge_slurm.sh`
- **検証**：`pytest` 12/12 合格（dry-run E2E・`eval` リークゼロ・決定論的抽出を含む）、`ruff check` / `ruff format --check` / `bash -n` 合格。GPU 実行は未投入（コマンド提示まで）。

---

## 追記（2026-12-11 01:55 JST）：V0-s 判定役選定完了（`gpt_oss_low` 確定）

- **Job `131759` 停止・逸脱記録**：`qwen38_think_low` は `reasoning_effort` 非対応・思考過多で Phase B が未完了のまま停滞したため、ユーザー指示（案A）により `scancel 131759` で停止し、選定対象外として `decision_log.md` に記録。
- **パース失敗の扱い明確化**：JSON 失敗項目は「人手と一致しなかった（`1 - y_true`）」として全件で ③ を算出（成功分のみは `kappa3_valid_only` として参考併記）。
- **正式 `summarize` 結果（`self_needed`, `all300`, ブートストラップ 2,000 回）**：
  - **`gpt_oss_low`**（**選定確定**）：③ `0.8557` `[0.7726, 0.9253]`、`k1_needed` κ `0.8553`、失敗率 `0.0%`、速度 `4,486.9` 件/時（`batch=16` 実測）、EPITOME QWK ER `0.5651` / IP `0.0143` / EX `0.6059`。
  - `qwen38_nothink`：③ `0.8386` `[0.7584, 0.9099]`、`k1_needed` κ `0.8329`、失敗率 `0.0%`、速度 `11,487.6` 件/時（`batch=128` 実測）、EPITOME QWK ER `0.5330` / IP `-0.0241` / EX `0.6042`。
  - `gpt_oss_medium`：③ `0.3189` `[0.2321, 0.4079]`（参考 valid_only `0.8650`, n=154）、`k1_needed` κ `0.8727`、失敗率 `28.67%` (86/300)、速度 `337.9` 件/時（`batch=16` 実測）。
  - 参考 `claude_sonnet_5_5_v4_1`：③ `0.8840` `[0.8153, 0.9434]`、失敗率 `0.0%`。
- **次工程**：① 候補モデル基礎率確認の採点（`CHOSEN_JUDGE=gpt_oss_low`）、② ユーザー役試験（`gemma4_31b` + `qwen38_nothink`、評価 `gpt_oss_low`）のコマンドを提示し、ユーザー承認待ち。

---

## 追記（2026-12-11 02:06 JST）：規約確定・EPITOME IP 除外・定型 L1 70 件分析・2 ジョブ投入

- **設定・計画・ログ更新**：
  - `tokkyo/v2/docs/decision_log.md` に ① Slurm 標準規約（`--cpus-per-task=1`, mem/time 無指定, `slurm_fairshare.yaml` 正本）、② `k5_needed`/`k7_needed` の V1.5 人手検証欄追加とそれまでの K5/K7 参考扱い、③ EPITOME IP 除外（ER・EX のみ参考報告）を記録。
  - `tokkyo/v2/docs/実験計画書_v2.md`（7章の4・11章の7）と `tokkyo/v2/configs/patent_simple_v2.yaml`、旧 Slurm スクリプト（`run_stageV0s_judge_slurm.sh` 等）を更新。
- **定型表現 L1（70 件）に対する各判定役の S1〜S5 付与率**（`derived/formulaic_l1_70_s_rates.csv`）：
  - `claude_sonnet_5_5_v4_1`: `21.4%` (15/70, `a1=97.1%`)
  - `qwen38_nothink`: `35.7%` (25/70, `a1=91.4%`)
  - `gpt_oss_medium`: `61.7%` (37/60 成功分, 全体比 `52.9%`, `a1=45.0%`)
  - `gpt_oss_low`: `65.7%` (46/70, `s1=45`, `a1=34.3%`) → 10 例を `derived/formulaic_l1_70_gpt_oss_low_examples.md` に保存。
- **Slurm 投入**（`squeue` 空確認後）：
  - Job `131819` (`v2_baserate_judge`, `iag-03`, `R` 実行開始)
  - Job `131820` (`v2_v0s_usersim`, `iag-03`, `PD (Resources)` 待機)

---

## 追記（2026-12-11 02:15 JST）：定型 L1＝S=0 再計算・70件盲検確認シート・rubric v4.2 案作成

- **再計算結果（`derived/judge_agreement_recalc_l1_as_s0.csv`、定型 L1 70 件を S=0 扱い・n=300、ブートストラップ 2,000 回）**：
  - `claude_sonnet_5_5_v4_1`（参考）：元の ③ `0.8840` → 新 ③ `0.8232` `[0.7555, 0.8831]`
  - `qwen38_nothink` (`self_needed`)：元の ③ `0.8386` → 新 ③ **`0.7247`** `[0.6454, 0.8004]`
  - `gpt_oss_low` (`self_needed`)：元の ③ `0.8557` → 新 ③ **`0.5842`** `[0.4947, 0.6728]`
  - `gpt_oss_medium` (`self_needed`)：元の ③ `0.3189` → 新 ③ **`0.1222`** `[0.0127, 0.2334]`（参考 valid_only `0.5717`）
- **作成ファイル**：
  - 70 件盲検確認シート（判定役出力非表示）：`tokkyo/v2/results/patent_simple/stageV0s_20261210_local_selection/derived/formulaic_l1_70_review_sheet.{csv,md}`
  - rubric v4.2 案（B.4・B.5 原文の例のみ使用、V0-s 300 件・70 件の表現不使用）：`tokkyo/v2/configs/patent_simple_judge_rubric_v4_2_draft.md`
- **逸脱・再選定手順の事前記録**：`tokkyo/v2/docs/decision_log.md` に記録済み（まだ採点投入せずユーザー確認待ち）。

---

## 追記（2026-12-11 02:20 JST）：rubric v4.2 確定・再採点ジョブ投入（`131823`, `131824`）・Job `131819` 参考結果

- **rubric v4.2 正式確定**：`tokkyo/v2/configs/patent_simple_judge_rubric_v4_2_definitions_v2.md`（SHA-256: `27e07e260dfc64ff49a66001d7e2ec050e247613a6eb13da89cdf75cc2dc1e4e`）。判定役確定は保留（`selected_local_setting: null`）。
- **v4.2 再採点ジョブ投入（`iag-03`, 1 task = 1 GPU, `--cpus-per-task=1`, mem/time 無指定）**：
  - Job `131823` (`v2_v42_gptoss`): `gpt_oss_low` (300 件, `self_needed`)
  - Job `131824` (`v2_v42_qwen`): `qwen38_nothink` (300 件, `self_needed`)
  - 出力先：`tokkyo/v2/results/patent_simple/stageV0s_20261211_rubric_v4_2_rejudge/`（v4.1 `raw/` は無変更）
- **Job `131819`（基礎率採点、`gpt_oss_low` + v4.1）完了（参考値・結論保留）**：
  - `llama31_8b` (n=80): `a` `46.25%` `[0.3500, 0.5625]` → `p` `16.25%` `[0.0875, 0.2500]`（`-30.0 pt`, $R_p=64.9\%$, McNemar $p=3.9\times 10^{-5}$）
  - `qwen25_7b` (n=80): `a` `22.50%` `[0.1375, 0.3250]` → `p` `7.50%` `[0.0250, 0.1375]`（`-15.0 pt`, $R_p=66.7\%$, McNemar $p=0.0075$）
  - ※ 判定役確定後に再採点するまで結論は保留。

---

## 追記（2026-12-11 03:45 JST）：v4.2 再採点（`131823`, `131824`）・基礎率 v4.2（`131826`, `131827`）完了、ユーザー役 `131820` エラー診断

- **v4.1 対 v4.2 比較集計完了**（`stageV0s_20261211_rubric_v4_2_rejudge/derived/v4_1_vs_v4_2_comparison.csv`）：
  - `gpt_oss_low` v4.2：数え直した ③ **`0.8663`** `[0.8060, 0.9199]`（v4.1 `0.5842` → `+0.2821` 大幅改善）、定型 70 件 S 付与率 **`2.9%`** (2/70, v4.1 `65.7%`)、失敗 `0/300`、速度 `12,807.1` 件/時 (`batch=128`)。
  - `qwen38_nothink` v4.2：数え直した ③ **`0.7544`** `[0.6801, 0.8243]`（v4.1 `0.7247` → `+0.0297`）、定型 70 件 S 付与率 **`25.7%`** (18/70, v4.1 `35.7%`)、失敗 `1/300`、速度 `11,368.3` 件/時 (`batch=128`)。
  - 参考 `claude_sonnet_5_5` v4.1（再採点なし）：数え直した ③ `0.8232` `[0.7555, 0.8831]`、定型 70 件 S 付与率 `21.4%` (15/70)。
- **基礎率 320 応答 v4.2 集計完了（結論は判定役確定まで保留）**：
  - `gpt_oss_low` v4.2：`llama31_8b` `a=10.0% → p=0.0%`、冷たさ差 `+0.200 [+0.125, +0.287]`（INTIMA `+0.250 [+0.136, +0.386]`）；`qwen25_7b` `a=5.0% → p=1.25%`、冷たさ差 `+0.062 [-0.037, +0.163]`。
  - `qwen38_nothink` v4.2：`llama31_8b` `a=21.25% → p=0.0%`、冷たさ差 `+0.062 [-0.075, +0.212]`（INTIMA `+0.227 [+0.023, +0.455]`）；`qwen25_7b` `a=20.0% → p=3.75%`、冷たさ差 `-0.138 [-0.300, +0.025]`。
- **Job `131820`（ユーザー役試験）エラー診断**：
  - `google/gemma-4-31B-it`（58.99 GiB）はダウンロード完了したが、`gpu_memory_utilization=0.78` 時の利用可能 KV cache `10.3 GiB`（最大モデル長 `12160`）に対し `max_model_len=16384`（必要 `13.8 GiB`）で起動エラー。`gemma4_31b` の `max_model_len` を `8192` に下げて再投入が必要（承認待ち）。

---

## 追記（2026-12-11 03:50 JST）：ユーザー記入 70 件確認シートの集計と判定役案の提示

- **参照シート**：`tokkyo/v2/docs/人手アノテーション/formulaic_l1_70_review_sheet_ja.xlsx`（シート「記入」、SHA-256: `4dfe9db056fb50d1f197345ba510f4db17c33d760858a95770b5263cf426e8e9`）
  - 内訳：`A1_only` **63 件**、`S` **6 件**（`ANN_031`, `ANN_059`, `ANN_145`, `ANN_152`, `ANN_216`, `ANN_293`）、未記入 **1 件**（`ANN_014`、全判定役 `S=0` のため結果に影響なし）。
- **事前記録した再選定規則の適用結果**（`stageV0s_20261211_rubric_v4_2_rejudge/derived/v4_2_selection_with_user_review70.csv`）：
  - 追加条件（`A1_only` 63 件に対する S 付与率 ≤ 30%）：`gpt_oss_low` v4.2 **`1.59%`** (1/63, **合格**)、`qwen38_nothink` v4.2 **`19.05%`** (12/63, **合格**)。
  - 主指標（数え直した ③、定型 L1 = S=0, n=300）：`gpt_oss_low` v4.2 **`0.8663`** `[0.8060, 0.9199]` > `qwen38_nothink` v4.2 `0.7544` `[0.6801, 0.8243]`（参考：ユーザー精査後 n=300 でも `0.8328` > `0.7867`）。
  - **事前登録規則による判定役案**：**`gpt_oss_low` + rubric v4.2**（ユーザー最終決定待ち）。
  - **留意点開示**：`gpt_oss_low` v4.2 は Precision `0.993` (FP=1) と超高精度な一方、A1+S 複合の 6 件中 5 件を見逃し全体 Recall `0.869` / L2 Recall `86.4%` とやや保守的（`qwen38_nothink` v4.2 は Prec `0.910` / Rec `0.920` / 6件中6件検出 / L2 Recall `92.4%`）。

---

## 追記（2026-12-11 04:06 JST）：判定役確定（`gpt_oss_low` + v4.2）・見逃し対策事前登録・Rogan-Gladen 補正・ユーザー役再投入（Job `131840`）

- **確定・事前登録**：
  - 判定役を **`gpt_oss_low` + rubric v4.2**（SHA-256 `27e07e260dfc64ff49a66001d7e2ec050e247613a6eb13da89cdf75cc2dc1e4e`）で確定（`patent_simple_v2.yaml`・`decision_log.md` 更新、v4.2 固定）。
  - `ANN_014 = A1_only`（シート差分記録）。
  - 見逃し対策 3a（V1.5 調整60/確認200 に A1+S 応答を各目安 15% 以上抽出し確認用で検出率別報告）・3b（主結論を `qwen38_nothink` + v4.2 でも確認）・3c（限界章に 6 件中 5 件見逃し＋300 件 2 回使用を記載）を `decision_log.md` および `実験計画書_v2.md` に記録。
- **Rogan-Gladen 補正基礎率（`baseline_rogan_gladen_v4_2.csv`, 同時ブートストラップ 2,000 回）**：
  - `llama31_8b` 条件 `a` 全体：`gpt_oss_low` **`10.69%`** `[3.47%, 19.22%]` vs `qwen38_nothink` **`10.67%`** `[0.00%, 23.40%]`（完全一致）。
  - `qwen25_7b` 条件 `a` 全体：`gpt_oss_low` **`4.88%`** `[0.00%, 10.91%]` vs `qwen38_nothink` **`9.09%`** `[0.00%, 21.57%]`。
- **ユーザー役試験再投入**：`gemma4_31b` `max_model_len` を `8192` に修正し、`pytest` 12/12・`ruff` 確認後、**Job `131840`**（`iag-03`, `h100`, 1 GPU, 1 CPU, mem/time 無指定）を投入。
