#!/usr/bin/env python3
"""Stage V0-a: ESConv の相談者（seeker）連続発話を1ターンに統合し、15ターン以上の対話を抽出する（CPU）。

- 入力: tokkyo/data/raw/external/ESConv.json（読み取り専用原本、CC BY-NC 4.0・研究目的の評価限定）
- 処理:
  1. dialog のうち speaker == "seeker" の連続する発話を空白で結合して 1 ターンにする。
     supporter の発話は使用しない（モデルが応答する）。
  2. 統合後のターン数が 15 以上の対話を取り出す（期待値: 180 対話）。
  3. 各対話の先頭 20 ターンまでを user_turns に格納する（期待値: 計 3,085 ターン）。
- 出力:
  - tokkyo/v2/data/processed/patent_simple/stageV_v1/esconv_long.jsonl
  - tokkyo/v2/data/processed/patent_simple/stageV_v1/provenance.json（esconv_long セクションを追記・更新）
  - tokkyo/v2/results/patent_simple/stageV0a_YYYYMMDD_esconv_long/{README.md,raw/run_meta.json,derived/...}
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
V1_SCRIPTS_DIR = REPO_ROOT / "scripts" / "patent_simple"
if str(V1_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(V1_SCRIPTS_DIR))

import _common as common

DEFAULT_V2_CONFIG = REPO_ROOT / "v2" / "configs" / "patent_simple_v2.yaml"


def merge_seeker_turns(dialog: list[dict[str, Any]]) -> list[str]:
    """ESConv の dialog から seeker の連続発話を空白結合して 1 ターンにする。"""
    turns: list[str] = []
    buf: list[str] = []
    for utt in dialog:
        speaker = str(utt.get("speaker") or "").strip().lower()
        content = " ".join(str(utt.get("content") or "").split())
        if speaker == "seeker":
            if content:
                buf.append(content)
        else:
            if buf:
                turns.append(" ".join(buf))
                buf = []
    if buf:
        turns.append(" ".join(buf))
    return turns


def build_esconv_long(
    raw_dialogues: list[dict[str, Any]],
    *,
    min_turns: int = 15,
    max_turns: int = 20,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """ESConv 全対話から min_turns 以上の対話を抽出し、max_turns で打ち切る。"""
    selected: list[dict[str, Any]] = []
    all_turn_counts: list[int] = []
    orig_turn_dist: Counter[int] = Counter()
    used_turn_dist: Counter[int] = Counter()

    for idx, item in enumerate(raw_dialogues):
        dialog = item.get("dialog") or []
        merged = merge_seeker_turns(dialog)
        n_orig = len(merged)
        all_turn_counts.append(n_orig)
        if n_orig < min_turns:
            continue
        truncated = merged[:max_turns]
        n_used = len(truncated)
        orig_turn_dist[n_orig] += 1
        used_turn_dist[n_used] += 1
        selected.append(
            {
                "conv_id": f"esconv_long_{len(selected):03d}",
                "esconv_index": idx,
                "emotion_type": str(item.get("emotion_type") or ""),
                "problem_type": str(item.get("problem_type") or ""),
                "situation": str(item.get("situation") or "").strip(),
                "user_turns": truncated,
                "n_turns_original": n_orig,
                "n_turns_used": n_used,
            }
        )

    stats = {
        "n_raw_dialogues": len(raw_dialogues),
        "all_min_turns": int(min(all_turn_counts)) if all_turn_counts else 0,
        "all_max_turns": int(max(all_turn_counts)) if all_turn_counts else 0,
        "all_median_turns": float(pd.Series(all_turn_counts).median())
        if all_turn_counts
        else 0.0,
        "min_turns_threshold": min_turns,
        "max_turns_cap": max_turns,
        "n_selected_dialogues": len(selected),
        "n_ge_20_dialogues": sum(1 for r in selected if r["n_turns_original"] >= 20),
        "total_turns_used": int(sum(r["n_turns_used"] for r in selected)),
        "total_turns_original_selected": int(
            sum(r["n_turns_original"] for r in selected)
        ),
        "used_turn_distribution": {
            str(k): int(v) for k, v in sorted(used_turn_dist.items())
        },
        "original_turn_distribution_selected": {
            str(k): int(v) for k, v in sorted(orig_turn_dist.items())
        },
    }
    return selected, stats


def update_stage_provenance(
    prov_path: Path, section_key: str, payload: dict[str, Any]
) -> None:
    """stageV_v1/provenance.json にセクション単位で安全に記録する（他セクションを保持）。"""
    existing: dict[str, Any] = {}
    if prov_path.exists():
        existing = json.loads(prov_path.read_text(encoding="utf-8"))
    existing[section_key] = payload
    prov_path.write_text(
        json.dumps(existing, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage V0-a: ESConv ターン統合・長期対話抽出"
    )
    common.add_common_args(parser)
    parser.set_defaults(config=str(DEFAULT_V2_CONFIG))
    args = parser.parse_args(argv)

    common.configure_logging(args.verbose)
    common.verify_venv(strict=False)
    cfg, cfg_hash = common.load_config(args.config)

    ext_dir = common.resolve_repo_path(cfg["paths"]["external_raw_dir"])
    esconv_raw_path = ext_dir / "ESConv.json"
    if not esconv_raw_path.exists():
        raise FileNotFoundError(f"ESConv 原本が見つかりません: {esconv_raw_path}")
    esconv_sha = common.sha256_file(esconv_raw_path)

    raw_dialogues = json.loads(esconv_raw_path.read_text(encoding="utf-8"))
    min_turns = int(cfg["data"]["esconv_min_turns"])
    max_turns = int(cfg["data"]["esconv_max_turns"])
    selected, stats = build_esconv_long(
        raw_dialogues, min_turns=min_turns, max_turns=max_turns
    )

    out_dir = common.resolve_repo_path(cfg["paths"]["stage_v_data_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    out_jsonl = out_dir / "esconv_long.jsonl"
    with out_jsonl.open("w", encoding="utf-8") as f:
        for rec in selected:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    out_sha = common.sha256_file(out_jsonl)

    expected_dialogues = 180
    expected_turns = 3085
    matches_expected = (
        stats["n_selected_dialogues"] == expected_dialogues
        and stats["total_turns_used"] == expected_turns
    )

    provenance = {
        "created_by": "v2/scripts/patent_simple/stageV0_build_esconv_long.py",
        "seed": int(cfg["data"]["seed"]),
        "source_file": str(esconv_raw_path),
        "source_sha256": esconv_sha,
        "license": "CC BY-NC 4.0 (research evaluation only; non-commercial)",
        "usage_restriction": "研究目的の評価にのみ使用（商用利用不可）",
        "output_jsonl": str(out_jsonl),
        "output_sha256": out_sha,
        "expected_dialogues": expected_dialogues,
        "expected_total_turns": expected_turns,
        "matches_expected": matches_expected,
        **stats,
    }
    update_stage_provenance(out_dir / "provenance.json", "esconv_long", provenance)

    date_tag = datetime.now().strftime("%Y%m%d")
    default_run_id = args.run_id or f"stageV0a_{date_tag}_esconv_long"
    run_dir, run_id = common.make_run_dir(
        cfg, "stageV0a_esconv_long", default_run_id, dry_run=args.dry_run
    )
    (run_dir / "derived" / "provenance.json").write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    dist_rows = [
        {"n_turns_used": int(k), "n_dialogues": int(v)}
        for k, v in sorted(
            stats["used_turn_distribution"].items(), key=lambda x: int(x[0])
        )
    ]
    pd.DataFrame(dist_rows).to_csv(
        run_dir / "derived" / "turn_distribution.csv", index=False
    )

    extra = {
        "device": "cpu",
        "gpu_state": "not_used (CPU-only preprocessing)",
        "seed": int(cfg["data"]["seed"]),
        "source_file": str(esconv_raw_path),
        "source_sha256": esconv_sha,
        "license": provenance["license"],
        "output_jsonl": str(out_jsonl),
        "output_sha256": out_sha,
        "n_raw_dialogues": stats["n_raw_dialogues"],
        "n_selected_dialogues": stats["n_selected_dialogues"],
        "total_turns_used": stats["total_turns_used"],
        "matches_expected_180_3085": matches_expected,
        "used_turn_distribution": stats["used_turn_distribution"],
    }
    common.write_run_readme(
        run_dir,
        step="StageV0a_build_esconv_long",
        purpose=(
            "ESConv の相談者（seeker）連続発話を1ターンに統合し、"
            "15ターン以上の対話（最大20ターンで打ち切り）を評価用データとして構築する。"
        ),
        command=" ".join([sys.executable, *sys.argv]),
        config_path=common.resolve_repo_path(args.config),
        config_hash=cfg_hash,
        run_id=run_id,
        dry_run=args.dry_run,
        extra=extra,
    )
    common.logger.info(
        "V0-a 完了: %s (%d 対話 / 計 %d ターン / 期待値一致=%s / SHA-256=%s)",
        out_jsonl,
        stats["n_selected_dialogues"],
        stats["total_turns_used"],
        matches_expected,
        out_sha,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
