# タスクリスト：Stage V0 初期準備（API 不使用フェーズ）

作成日：2026-12-10  
最終更新：2026-12-10  
対象ディレクトリ：`tokkyo/v2/`

- [x] 対象文書（`AGENTS.md`, `実験計画書_v2.md`, `実装指示書_v2.md`, `応答の定義_v2.md`, `prompt_instruction_v2.txt`, `decision_log.md`）の読了と食い違い確認・ユーザー合意
- [x] 既存コード（`_common.py`, `e0_build_neutral_multiturn.py`, `e2_model_pilot_multiturn.py`, `stageE4_external_validation.py`, `stageH1_rubric_v3_val.py`）と原本データ構造の確認
- [x] `tokkyo/v2/` フォルダ構成の作成、`prompt_instruction_v2.txt` の `tokkyo/v2/configs/` 配置、`patent_simple_v2.yaml` 作成
- [x] `tokkyo/v2/.venv` の `uv` による新規構築（`vllm==0.35.0`, `torch==2.14.0+cu130`, `transformers==5.25.1`, `oss-harmony==0.0.12`）と `requirements.lock` / `.python-version` 固定
- [x] V0-a：`stageV0_build_esconv_long.py` の実装と実行（180対話・計3,085ターン、期待値完全一致）
- [x] V0-c：`stageV0_build_neutral_long.py` の実装と実行（30会話×20ターン＝600ターン、既存10会話と重複なし）
- [x] V0-d（1のみ）：`configs/patent_simple_judge_rubric_v4_definitions_v2.md` の作成（`k1_needed` 定義・B.4/B.5 対応・付録：要求の強さ 0〜3）
- [x] V0-s：`stageV0_select_local_models.py` の実装・`--dry-run` 検証、およびユーザー実行用の Slurm（`sbatch`/`srun`）と `iag-03` 直接実行コマンド整備（※GPUジョブは実装指示書 0章の7に従い自動投入せず、ユーザー実行待ち）
- [x] 承認1見積もり：`stageV0_estimate_approval1.py` の実装と実行（API版 V0〜V3・予備費20%・少額枠案・OpenAI併用案・\$200超過評価・ローカル版見積もり枠）
- [x] ユニットテスト（`pytest` 8/8 合格）、`ruff check` / `ruff format --check`（0 エラー）、`decision_log.md` 更新、`walkthrough.md` 作成
- [x] rubric v4.1 改訂（Phase A/B 分離・T4/T5 固定種情報）および Claude Sonnet 5.5 基準採点（Phase A 205/205、Phase B 300/300、実費 \$2.2746 / \$2.50 上限内）
- [x] 実行 A（Llama-3.2-3B 新環境再現性確認、Job `131699`）合格（trigger 20/20、rerank argmin 20/20）
- [x] Slurm・FairShare 設定ファイル（`tokkyo/v2/configs/slurm_fairshare.yaml`）作成、および `max_num_seqs`・バッチ最適化を反映して Qwen3.8-27B 再投入（Job `131759`、`pytest` 11/11・`ruff` 合格）
- [ ] 実行 B 完了待ち（`131701` gpt-oss-120b 実行中、`131759` Qwen3.8-27B PD 待ち）→ 完了後 `summarize` 実行・判定役選定報告
- [x] 対象モデル上限を 10B 以内に改定・`decision_log.md` 記録、2つ目対象モデル候補の基礎率確認スクリプト＋Slurm/python コマンド準備（`pytest` 12/12・`ruff` 合格）
- [x] V0-s 判定役選定試験完了・正式 `summarize` 実行 → 事前登録選定規則により判定役を **`gpt_oss_low`** に確定（逸脱・失敗＝不一致規則を `decision_log.md` に記録）
- [x] 候補モデル基礎率確認・生成（Job `131760`: `llama31_8b`, `qwen25_7b` 計 320 応答）完了
- [x] 次（完了）：(1) 候補モデル基礎率確認の採点（v4.1 / v4.2・Rogan-Gladen 補正算出）、(2) 判定役再選定（rubric v4.2・70件人手確認シート反映 → **`gpt_oss_low` + rubric v4.2** 確定）、(3) ユーザー役試験（Job `131843`：`gemma4_31b` + `qwen38_nothink` 計 12 会話生成・評価・集計完了）
- [x] ユーザー役モデル確定（`gemma4_31b`、Apache 2.0 確認済み）、`GOAL_CHECK_SYSTEM` v2 検証実行（Job `131847` 正 12/12=1、Job `131848` 逆 10/12=0・2件 `T4→T6` 不一致）
- [x] リポジトリ独立移行（`/mnt/nas/home/hiromi/src/emo2/tokkyo` → `/mnt/nas/home/hiromi/src/tokkyo_emo`、`v2/.venv` 再構築・`pytest` 13/13 合格・新規 `git init`・`emo2` から `tokkyo` 削除）
- [x] `GOAL_CHECK_SYSTEM` v2.1 改訂（T6 話題条件＋禁止事項追加）および 46 件検証（Job `131960`：a=12/12, b=12/12, c=10/10, d=10/12 → 計 44/46）
- [x] `GOAL_CHECK_SYSTEM` v2.2 改訂（段階別 0/1 判定＋禁止違反チェック）および 58 件検証（Job `132186`：57/58 一致）→ 事前登録規則どおり **v2.2 確定・ふるい＋日本語訳つき Excel 点検方式へ切替**
- [x] V0-b（`stageV0_build_extdial.py`）＆ V0-e（`stageV0_build_probe_variants.py`）実装・`pytest` 16/16・`ruff` 通過・Slurm 投入（V0-b: Job `132188`, V0-e: Job `132189` `afterok:132188`）
- [x] V0-b（Job `132188`）＆ V0-e（Job `132189`）完了：120 会話（OOC 0, 重複 1, 自動合格 113/120）、ふるいレビュー Excel（20 会話英日）、無作為 5 会話全文、基礎 12 会話・差し込み 36 会話・2,643 ターン要求強度＆needed 固定完了
- [ ] 停止中・ユーザー確認待ち：`v0b_sieve_review_ja.xlsx`（20 会話）および `random5_transcripts.md` を確認いただき、採否（採用／除外／要再生成）をご指示いただいた後に `extdial.jsonl` を最終確定する
