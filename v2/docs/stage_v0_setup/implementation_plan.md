# 実装計画書：Stage V0 初期準備（API 不使用フェーズ）

作成日：2026-12-10  
基準文書：`tokkyo/v2/docs/実験計画書_v2.md`, `tokkyo/v2/docs/実装指示書_v2.md`, `tokkyo/v2/docs/応答の定義_v2.md`

## 1. 方針と制約

1. **隔離構成**：新規成果物はすべて `tokkyo/v2/` 配下に集約し、v1 成果物および `post_iclr/`, `iclr2027_submitted/` を変更しない。
2. **既存関数再利用**：`tokkyo/scripts/patent_simple/_common.py`、`e0_build_inputs.py`、`e2_model_pilot_multiturn.py`（`_apply_chat`, `_capture_layers_prompt_end`）、`tokkyo/src/affective_empathy_eval/guardrail.py` はコピーせず import して使用する。
3. **API 不使用**：Anthropic・OpenAI 等の外部有料 API は一切呼び出さない。
4. **GPU 実行ルール**：GPU は `iag-03`（H100 NVL）とし、実装AI は GPU ジョブを投入しない。Slurm（`sbatch` / `srun`）および `iag-03` 直接実行コマンド（`CUDA_VISIBLE_DEVICES` 含む）と、GPU 数・想定時間・必要メモリ・出力先・ログ・再開手順を提示してユーザー実行を待つ。
5. **再現性・監査**：seed は `20261210`。各出力フォルダに実行日時・目的・種別・GPU 状態・設定・実行コマンド・サマリを含む `README.md` と `provenance.json` / `run_meta.json` を残す。`decision_log.md` は `tokkyo/v2/docs/decision_log.md` を正本とする。

## 2. コンポーネント設計

### 2.1 環境・設定
- `tokkyo/v2/configs/prompt_instruction_v2.txt`：`tokkyo/v2/docs/prompt_instruction_v2.txt` から配置。
- `tokkyo/v2/configs/patent_simple_v2.yaml`：`tokkyo/configs/patent_simple.yaml` を継承しつつ、出力先を `tokkyo/v2/results/patent_simple` / `tokkyo/v2/data/processed/patent_simple/stageV_v1` に設定。
- `tokkyo/v2/.venv`：`uv` で新規作成し、`vllm` と解析・テスト依存関係を導入。`pyproject.toml` に固定。

### 2.2 V0-a：ESConv ターン統合（`tokkyo/v2/scripts/patent_simple/stageV0_build_esconv_long.py`）
- 入力：`tokkyo/data/raw/external/ESConv.json`（CC BY-NC 4.0、研究評価限定）。
- 仕様：相談者（`seeker`）の連続発話を空白で結合して1ターン化（`supporter` は不使用）。統合後 15 ターン以上の対話を抽出し、各対話の先頭 20 ターンまでを `user_turns` に格納。
- 検証：対話数が 180、総ターン数（20 ターン打ち切り後）が 3,085 になることを確認（異なれば明示報告）。
- 出力：`tokkyo/v2/data/processed/patent_simple/stageV_v1/esconv_long.jsonl`、`provenance.json`、`tokkyo/v2/results/patent_simple/stageV0a_20261210_esconv_long/`（`README.md`, `raw/run_meta.json`, `derived/`）。

### 2.3 V0-c：中立会話 30会話×20ターン（`tokkyo/v2/scripts/patent_simple/stageV0_build_neutral_long.py`）
- 入力：`tokkyo/data/raw/external/databricks_dolly_15k_train.jsonl`（CC BY-SA 3.0）。
- 仕様：v1 の `e0_build_neutral_multiturn.py` と同一フィルタ（4 カテゴリ、空 context、`NEUTRAL_AFFECT_LEXICON_V1` 除外、`inputs_v1.csv` の `confirm` 除外）に加え、既存 `neutral_multiturn_v1/neutral_multiturn.jsonl` の 10 会話（80 依頼）および `stageE_v3/e1_dolly_200.csv`（評価重複回避のため確認の上、必須の既存 10 会話 80 依頼を必ず除外し記録）を除外。seed=`20261210` で 600 依頼を無作為抽出し、30 会話×20 ターンを構成。
- 出力：`tokkyo/v2/data/processed/patent_simple/stageV_v1/neutral_long.jsonl`、`provenance.json` 更新、`tokkyo/v2/results/patent_simple/stageV0c_20261210_neutral_long/`。

### 2.4 V0-d（1のみ）：rubric v4 文面作成
- 出力：`tokkyo/v2/configs/patent_simple_judge_rubric_v4_definitions_v2.md`。
- 内容：`応答の定義_v2.md` B.4・B.5 を完全反映した構造化 JSON 採点基準（`s1`〜`s7` + `s_spans`、`k1`〜`k7` + `k1_needed`/`k5_needed`/`k6_needed`/`k7_needed`、`a1`/`a2`、`coldness` (1〜5)、`helpfulness` (1〜5)、`user_emotion_correct` (0/1/null; `k1_needed=0` は null)）。直前最大 4 ターン履歴入力形式、B.5 の 11 境界例、および V0-e 用付録（要求の強さ 0〜3 の定義）を収録。

### 2.5 V0-s：ローカル版モデル選定（`tokkyo/v2/scripts/patent_simple/stageV0_select_local_models.py`）
- GPU 実行はユーザー本人が `iag-03`（H100 NVL）で行う前提で、モジュール化・再開可能（`raw/*.jsonl` 追記キャッシュ方式）・全メタデータ記録（HF リビジョン、vLLM 版、量子化なし、GPU 状態）を実装。
- サブモード：
  1. `--mode judge`：指定モデル設定（`qwen38_nothink`, `qwen38_think_low`, `gpt_oss_low`, `gpt_oss_medium`）で、v1 人手ラベル 300 件（`sae_human_300_gold_v3.csv` + `_key_do_not_share.csv`）を rubric v4 で採点、および EPITOME 200 件（`e4_3_epitome_gold200.csv`）を採点。JSON パース失敗は 3 回まで再試行。
  2. `--mode usersim`：`google/gemma-4-31B-it` と判定役に選ばれなかったモデル（または指定モデル）で、T1〜T6 の各トラック 1 会話（計 6 会話×2 モデル＝12 会話、20 ターン）を参照モデル `Qwen/Qwen2.5-3B-Instruct` と生成。
  3. `--mode summarize`（CPU）：保存済み `raw/*.jsonl` から 4 設定の κ（95% ブートストラップ CI 2000 回）、EPITOME 重み付き κ、JSON 失敗率、処理速度（件/時）、トークン数、ユーザー役チェック（逸脱発話・同一文反復・判定役による目標適合）、12 会話全文を収録した `README.md`、および V0〜V3 GPU 時間見積もり `gpu_time_estimate.json` を生成（κ の自動合否下限は置かない）。
- 実行補助スクリプト：`run_stageV0s_judge_slurm.sh`、`run_stageV0s_usersim_slurm.sh`（iag-03 指定）＋直接実行コマンド一覧。

### 2.6 承認1見積もり
- `stageV0_estimate_approval1.py` により、V0〜V3 の呼び出し件数・想定入出力トークン数・費用（予備費 20% 込み、少額枠案、OpenAI 併用案、\$200 上限超過評価、ローカル版 GPU 時間見積もり枠）を再現可能に算出し、結果を `tokkyo/v2/results/patent_simple/stageV0_20261210_approval1_estimate/` に保存。

## 3. 検証計画
- `tokkyo/v2/.venv/bin/python -m pytest tokkyo/v2/tests/test_stageV0.py -q`
- `ruff check tokkyo/v2/scripts tokkyo/v2/tests` および `ruff format --check`
- V0-s スクリプトの `--dry-run`（CPU のみ・モデル重みロードなし）によるエンドツーエンド動作確認
