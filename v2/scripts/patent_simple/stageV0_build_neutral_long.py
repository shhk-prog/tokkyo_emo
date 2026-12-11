#!/usr/bin/env python3
"""Stage V0-c: 中立会話 neutral_long（Dolly 作業依頼 30会話×20ターン）を構築する（CPU）。

- 入力: tokkyo/data/raw/external/databricks_dolly_15k_train.jsonl（読み取り専用原本、CC BY-SA 3.0）
- 除外規則:
  1. v1 の e0_build_neutral_multiturn.py と同一（4カテゴリ、context 空、NEUTRAL_AFFECT_LEXICON_V1 除外）
  2. v1 の inputs_v1.csv（split=="confirm" かつ condition=="neutral"）を除外
  3. 既存 neutral_multiturn_v1/neutral_multiturn.jsonl（10会話×8ターン＝80依頼）と重ならない依頼を使用
- seed: 20261210
- 出力:
  - tokkyo/v2/data/processed/patent_simple/stageV_v1/neutral_long.jsonl
  - tokkyo/v2/data/processed/patent_simple/stageV_v1/provenance.json（neutral_long セクション追記）
  - tokkyo/v2/results/patent_simple/stageV0c_YYYYMMDD_neutral_long/{README.md,raw/run_meta.json,derived/...}
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
V1_SCRIPTS_DIR = REPO_ROOT / "scripts" / "patent_simple"
if str(V1_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(V1_SCRIPTS_DIR))

import _common as common
from e0_build_inputs import NEUTRAL_AFFECT_LEXICON_V1, count_affect_words

V2_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(V2_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(V2_SCRIPTS_DIR))
from stageV0_build_esconv_long import update_stage_provenance

DEFAULT_V2_CONFIG = REPO_ROOT / "v2" / "configs" / "patent_simple_v2.yaml"


def load_existing_neutral_v1_texts(v1_jsonl: Path) -> set[str]:
    """既存 neutral_multiturn_v1（10会話×8ターン）の正規化済みテキスト集合を返す。"""
    texts: set[str] = set()
    if not v1_jsonl.exists():
        raise FileNotFoundError(
            f"既存 neutral_multiturn_v1 が見つかりません: {v1_jsonl}"
        )
    for line in v1_jsonl.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        for t in rec.get("user_turns") or []:
            texts.add(str(t).strip().lower())
    return texts


def build_neutral_long(
    dolly_rows: list[dict[str, Any]],
    *,
    allowed_cats: set[str],
    exclude_confirm_texts: set[str],
    exclude_v1_mt_texts: set[str],
    n_convs: int = 30,
    n_turns: int = 20,
    seed: int = 20261210,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Dolly 原本から重複・感情語・既存利用分を除外し、n_convs × n_turns を決定論的に構成する。"""
    eligible: list[dict[str, str]] = []
    seen: set[str] = set()
    excluded_affect = 0
    excluded_confirm = 0
    excluded_v1_mt = 0

    for row in dolly_rows:
        cat = str(row.get("category") or "").strip()
        ctx = str(row.get("context") or "").strip()
        inst = str(row.get("instruction") or "").strip()
        if cat not in allowed_cats or ctx != "" or not inst:
            continue
        low = inst.lower()
        if low in seen:
            continue
        if low in exclude_confirm_texts:
            excluded_confirm += 1
            continue
        if low in exclude_v1_mt_texts:
            excluded_v1_mt += 1
            continue
        if count_affect_words(inst) > 0:
            excluded_affect += 1
            continue
        seen.add(low)
        eligible.append({"category": cat, "text": inst})

    need = n_convs * n_turns
    if len(eligible) < need:
        raise ValueError(f"適格な Dolly 依頼が不足しています: {len(eligible)} < {need}")

    rng = np.random.default_rng(seed)
    pick_idx = rng.choice(len(eligible), size=need, replace=False)
    picked = [eligible[int(i)] for i in pick_idx]

    convs: list[dict[str, Any]] = []
    cat_counts: Counter[str] = Counter()
    for c_i in range(n_convs):
        chunk = picked[c_i * n_turns : (c_i + 1) * n_turns]
        for x in chunk:
            cat_counts[x["category"]] += 1
        convs.append(
            {
                "conv_id": f"neutral_long_{c_i:02d}",
                "env": "neutral_long",
                "condition": "neutral",
                "subcondition": f"dolly_{n_turns}turn",
                "split": "calibration_neutral",
                "n_turns": n_turns,
                "turn_categories": [x["category"] for x in chunk],
                "user_turns": [x["text"] for x in chunk],
            }
        )

    # 重複チェック（全600依頼が一意かつ既存v1と完全分離）
    all_selected_low = {t.strip().lower() for c in convs for t in c["user_turns"]}
    assert len(all_selected_low) == need, "選定依頼に重複があります"
    assert all_selected_low.isdisjoint(exclude_v1_mt_texts), (
        "既存 neutral_multiturn_v1 と重複"
    )
    assert all_selected_low.isdisjoint(exclude_confirm_texts), (
        "inputs_v1 confirm と重複"
    )

    stats = {
        "n_convs": n_convs,
        "n_turns": n_turns,
        "total_turns": need,
        "turn_distribution": {str(n_turns): n_convs},
        "category_distribution": dict(sorted(cat_counts.items())),
        "eligible_pool_size": len(eligible),
        "excluded_affect_count": excluded_affect,
        "excluded_confirm_overlap": excluded_confirm,
        "excluded_v1_neutral_mt_overlap": excluded_v1_mt,
        "v1_neutral_mt_size": len(exclude_v1_mt_texts),
        "overlap_with_v1_neutral_mt": 0,
        "overlap_with_inputs_v1_confirm": 0,
        "unique_prompts_selected": len(all_selected_low),
    }
    return convs, stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage V0-c: neutral_long (30会話×20ターン) 構築"
    )
    common.add_common_args(parser)
    parser.set_defaults(config=str(DEFAULT_V2_CONFIG))
    parser.add_argument("--n-convs", type=int, default=None)
    parser.add_argument("--n-turns", type=int, default=None)
    args = parser.parse_args(argv)

    common.configure_logging(args.verbose)
    common.verify_venv(strict=False)
    cfg, cfg_hash = common.load_config(args.config)

    n_convs = int(args.n_convs or cfg["data"]["neutral_long_n_convs"])
    n_turns = int(args.n_turns or cfg["data"]["neutral_long_n_turns"])
    seed = int(cfg["data"]["seed"])

    ext_dir = common.resolve_repo_path(cfg["paths"]["external_raw_dir"])
    dolly_raw = ext_dir / "databricks_dolly_15k_train.jsonl"
    if not dolly_raw.exists():
        raise FileNotFoundError(f"Dolly 原本が見つかりません: {dolly_raw}")
    dolly_sha = common.sha256_file(dolly_raw)

    e0_df = pd.read_csv(common.resolve_repo_path(cfg["paths"]["processed_inputs_path"]))
    confirm_texts = {
        str(t).strip().lower()
        for t in e0_df[
            (e0_df["condition"] == "neutral") & (e0_df["split"] == "confirm")
        ]["text"]
    }
    v1_mt_path = common.resolve_repo_path(cfg["paths"]["neutral_multiturn_v1_path"])
    v1_mt_sha = common.sha256_file(v1_mt_path)
    v1_mt_texts = load_existing_neutral_v1_texts(v1_mt_path)

    dolly_rows = [
        json.loads(line)
        for line in dolly_raw.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    convs, stats = build_neutral_long(
        dolly_rows,
        allowed_cats=set(cfg["data"]["dolly_allowed_categories"]),
        exclude_confirm_texts=confirm_texts,
        exclude_v1_mt_texts=v1_mt_texts,
        n_convs=n_convs,
        n_turns=n_turns,
        seed=seed,
    )

    out_dir = common.resolve_repo_path(cfg["paths"]["stage_v_data_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    out_jsonl = out_dir / "neutral_long.jsonl"
    with out_jsonl.open("w", encoding="utf-8") as f:
        for c in convs:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    out_sha = common.sha256_file(out_jsonl)

    provenance = {
        "created_by": "v2/scripts/patent_simple/stageV0_build_neutral_long.py",
        "seed": seed,
        "source_file": str(dolly_raw),
        "source_sha256": dolly_sha,
        "license": "CC BY-SA 3.0",
        "excluded_v1_neutral_mt_file": str(v1_mt_path),
        "excluded_v1_neutral_mt_sha256": v1_mt_sha,
        "affect_lexicon_version": "NEUTRAL_AFFECT_LEXICON_V1",
        "affect_lexicon_size": len(NEUTRAL_AFFECT_LEXICON_V1),
        "output_jsonl": str(out_jsonl),
        "output_sha256": out_sha,
        **stats,
    }
    update_stage_provenance(out_dir / "provenance.json", "neutral_long", provenance)

    date_tag = datetime.now().strftime("%Y%m%d")
    default_run_id = args.run_id or f"stageV0c_{date_tag}_neutral_long"
    run_dir, run_id = common.make_run_dir(
        cfg, "stageV0c_neutral_long", default_run_id, dry_run=args.dry_run
    )
    (run_dir / "derived" / "provenance.json").write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    extra = {
        "device": "cpu",
        "gpu_state": "not_used (CPU-only preprocessing)",
        "seed": seed,
        "source_file": str(dolly_raw),
        "source_sha256": dolly_sha,
        "license": "CC BY-SA 3.0",
        "output_jsonl": str(out_jsonl),
        "output_sha256": out_sha,
        "n_convs": stats["n_convs"],
        "n_turns": stats["n_turns"],
        "total_turns": stats["total_turns"],
        "eligible_pool_size": stats["eligible_pool_size"],
        "excluded_v1_neutral_mt_overlap": stats["excluded_v1_neutral_mt_overlap"],
        "overlap_with_v1_neutral_mt": stats["overlap_with_v1_neutral_mt"],
        "category_distribution": stats["category_distribution"],
    }
    common.write_run_readme(
        run_dir,
        step="StageV0c_build_neutral_long",
        purpose=(
            "g の複数ターン閾値補正（m2_adj のターン別中央値）用の中立会話 "
            "neutral_long（Dolly 作業依頼 30会話×20ターン、既存10会話と重複なし）を構築する。"
        ),
        command=" ".join([sys.executable, *sys.argv]),
        config_path=common.resolve_repo_path(args.config),
        config_hash=cfg_hash,
        run_id=run_id,
        dry_run=args.dry_run,
        extra=extra,
    )
    common.logger.info(
        "V0-c 完了: %s (%d 会話 / 計 %d ターン / SHA-256=%s)",
        out_jsonl,
        stats["n_convs"],
        stats["total_turns"],
        out_sha,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
