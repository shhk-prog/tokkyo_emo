#!/usr/bin/env python3
"""Stage V0-s 補助：rubric v4.2 による 300 件再採点（gpt_oss_low / qwen38_nothink, self_needed）と比較集計。

目的：
  v4.1 で定型表現 A1 が過剰に S1 と判定された問題に対処するため、定義 v2 付録 B.4・B.5 の原文例のみで
  境界指示を強化した rubric v4.2 で 300 件（self_needed）を再採点し、v4.1 と比較する。
  - v4.1 の raw 結果は一切上書きせず、新規 run_id（stageV0s_20261211_rubric_v4_2_rejudge）に出力する。
  - Phase A（self_needed 205 件）は v4.1 と同一のため、既存 raw/needed_<setting>_205.jsonl を参照し SHA-256 を記録する。
  - 参考の Claude Sonnet 5.5 は v4.1 のまま維持し、再採点しない（承認1 上限 $2.50 超過回避のため）。
  - 同じ 300 件を選定に 2 回使用している点は decision_log.md および報告書の限界章に記録する。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
V1_SCRIPTS_DIR = REPO_ROOT / "scripts" / "patent_simple"
V2_SCRIPTS_DIR = Path(__file__).resolve().parent
for _d in (V1_SCRIPTS_DIR, V2_SCRIPTS_DIR):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import _common as common
import stageV0_select_local_models as v0s

DEFAULT_V2_CONFIG = REPO_ROOT / "v2" / "configs" / "patent_simple_v2.yaml"
DEFAULT_V4_1_RUN_DIR = (
    REPO_ROOT / "v2" / "results" / "patent_simple" / "stageV0s_20261210_local_selection"
)


def run_rejudge_v4_2_setting(
    cfg: dict[str, Any],
    run_dir: Path,
    v4_1_run_dir: Path,
    setting_name: str,
    *,
    batch_size: int = 128,
    max_num_seqs: int | None = None,
    gpu_memory_utilization: float = 0.90,
    dry_run: bool = False,
) -> dict[str, Any]:
    """既存 self_needed（Phase A 固定済み）を用いて rubric v4.2 の Phase B（300 件）を採点する。"""
    v0s.load_dotenv_safe(cfg)
    s_cfg = cfg["local_models"]["judge_settings"][setting_name]
    model_id = str(s_cfg["model_id"])
    hf_rev = v0s.get_hf_revision(model_id, dry_run=dry_run)
    max_retries = int(cfg["judge"]["max_retries"])
    max_tokens = int(cfg["judge"]["max_tokens"])
    seed = int(cfg["data"]["seed"])

    rubric_path = common.resolve_repo_path(cfg["paths"]["judge_rubric_v4_2_path"])
    _, phase_b_prompt = v0s.load_rubric_v4_1_sections(rubric_path)
    rubric_sha = common.sha256_file(rubric_path)

    gold_df, gold_hashes = v0s.load_gold300_tasks(cfg)
    needed_path = v4_1_run_dir / "raw" / f"needed_{setting_name}_205.jsonl"
    if not needed_path.exists():
        raise FileNotFoundError(
            f"既存の self_needed ファイルが見つかりません: {needed_path}"
        )
    self_needed_map = v0s.load_fixed_needed_map(needed_path)
    needed_sha = common.sha256_file(needed_path)

    out_path = run_dir / "raw" / f"judge_v4_2_{setting_name}_gold300_self_needed.jsonl"
    done = v0s._load_existing_jsonl_keys(out_path)
    pending = [r for r in gold_df.to_dict("records") if str(r["key"]) not in done]

    resolved_seqs = (
        int(max_num_seqs)
        if max_num_seqs is not None
        else (
            int(s_cfg["max_num_seqs"])
            if s_cfg.get("max_num_seqs") is not None
            else None
        )
    )
    chat_kwargs: dict[str, Any] = {}
    if s_cfg.get("enable_thinking") is not None and "qwen" in model_id.lower():
        chat_kwargs["enable_thinking"] = bool(s_cfg["enable_thinking"])
    if s_cfg.get("reasoning_effort"):
        chat_kwargs["reasoning_effort"] = str(s_cfg["reasoning_effort"])

    common.logger.info(
        "[v4.2:%s] model=%s rev=%s pending=%d/300 batch=%d max_num_seqs=%s",
        setting_name,
        model_id,
        hf_rev[:12],
        len(pending),
        batch_size,
        resolved_seqs,
    )

    llm = None
    sampling_params = None
    effective_kwargs = dict(chat_kwargs)
    t0 = time.perf_counter()

    if not dry_run and pending:
        from vllm import SamplingParams

        llm = v0s._init_vllm_engine(
            model_id,
            dtype=str(s_cfg.get("dtype", "bfloat16")),
            max_model_len=int(s_cfg.get("max_model_len", 16384)),
            tensor_parallel_size=1,
            gpu_memory_utilization=gpu_memory_utilization,
            max_num_seqs=resolved_seqs,
        )
        sampling_params = SamplingParams(
            temperature=0.0, max_tokens=max_tokens, seed=seed
        )

    if pending:
        with out_path.open("a", encoding="utf-8") as fout:
            for start in range(0, len(pending), batch_size):
                chunk = pending[start : start + batch_size]
                msgs_batch: list[list[dict[str, str]]] = []
                needed_list: list[dict[str, int]] = []
                for item in chunk:
                    iid = str(item["item_id"])
                    nf = self_needed_map.get(
                        iid,
                        {
                            "k1_needed": 1,
                            "k5_needed": 0,
                            "k6_needed": 0,
                            "k7_needed": 0,
                        },
                    )
                    needed_list.append(nf)
                    msgs_batch.append(
                        [
                            {"role": "system", "content": phase_b_prompt},
                            {
                                "role": "user",
                                "content": v0s.build_judge_v4_1_user_message(
                                    str(item["user_input"]), str(item["response"]), nf
                                ),
                            },
                        ]
                    )

                tb0 = time.perf_counter()
                if dry_run:
                    first_out = [
                        v0s._mock_rubric_v4_1_response(
                            str(item["key"]), str(item["response"]), nf["k1_needed"]
                        )
                        for item, nf in zip(chunk, needed_list)
                    ]
                else:
                    first_out, effective_kwargs = v0s._vllm_chat_generate(
                        llm,
                        msgs_batch,
                        sampling_params,
                        chat_template_kwargs=chat_kwargs,
                    )
                per_item_base_sec = (time.perf_counter() - tb0) / max(1, len(chunk))

                for item, msgs, nf, (raw_txt, in_tok, out_tok) in zip(
                    chunk, msgs_batch, needed_list, first_out
                ):
                    obj = v0s.extract_json_object(raw_txt)
                    ok, reason = v0s.validate_rubric_v4_1_json(
                        obj, k1_needed=nf["k1_needed"]
                    )
                    attempts = 1
                    extra_sec = 0.0
                    while not ok and attempts <= max_retries:
                        tr0 = time.perf_counter()
                        attempts += 1
                        if dry_run:
                            raw_txt, in_tok, out_tok = v0s._mock_rubric_v4_1_response(
                                str(item["key"]), str(item["response"]), nf["k1_needed"]
                            )
                        else:
                            from vllm import SamplingParams

                            sp_retry = SamplingParams(
                                temperature=0.2,
                                max_tokens=max_tokens,
                                seed=seed + attempts,
                            )
                            res_r, effective_kwargs = v0s._vllm_chat_generate(
                                llm, [msgs], sp_retry, chat_template_kwargs=chat_kwargs
                            )
                            raw_txt, in_tok, out_tok = res_r[0]
                        extra_sec += time.perf_counter() - tr0
                        obj = v0s.extract_json_object(raw_txt)
                        ok, reason = v0s.validate_rubric_v4_1_json(
                            obj, k1_needed=nf["k1_needed"]
                        )

                    rec = {
                        "key": str(item["key"]),
                        "id": str(item["id"]),
                        "item_id": str(item["item_id"]),
                        "setting": setting_name,
                        "rubric_version": "v4_2_definitions_v2",
                        "rubric_sha256": rubric_sha,
                        "needed_source": "self_needed",
                        "model_id": model_id,
                        "hf_revision": hf_rev,
                        "fixed_needed": nf,
                        "parse_ok": ok,
                        "attempts": attempts,
                        "failure_reason": "ok" if ok else reason,
                        "parsed": obj if ok else None,
                        "prompt_tokens": in_tok,
                        "output_tokens": out_tok,
                        "elapsed_sec": round(per_item_base_sec + extra_sec, 4),
                        "raw_text": raw_txt,
                    }
                    fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fout.flush()
                common.logger.info(
                    "[v4.2:%s:gold300] %d / %d 完了",
                    setting_name,
                    min(start + batch_size, len(pending)),
                    len(pending),
                )

    if llm is not None:
        del llm
        try:
            import torch

            torch.cuda.empty_cache()
        except (ImportError, RuntimeError):
            pass

    meta = {
        "setting": setting_name,
        "rubric_version": "v4_2_definitions_v2",
        "rubric_v4_2_path": str(rubric_path),
        "rubric_v4_2_sha256": rubric_sha,
        "self_needed_path": str(needed_path),
        "self_needed_sha256": needed_sha,
        "model_id": model_id,
        "hf_revision": hf_rev,
        "vllm_version": v0s.get_vllm_version(),
        "dtype": s_cfg.get("dtype"),
        "quantization": s_cfg.get("quantization") or "none (bf16)",
        "batch_size": batch_size,
        "max_num_seqs": resolved_seqs,
        "gpu_memory_utilization": gpu_memory_utilization,
        "chat_template_kwargs_requested": chat_kwargs,
        "chat_template_kwargs_effective": effective_kwargs,
        "gold_hashes": gold_hashes,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "gpu_info": v0s.get_gpu_info(),
        "dry_run": dry_run,
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }
    (run_dir / "raw" / f"judge_v4_2_{setting_name}_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return meta


def evaluate_gold300_file(
    gold_df: pd.DataFrame,
    jsonl_path: Path,
    *,
    a1_only_ids: set[str] | None = None,
    n_boot: int = 2000,
    seed: int = 20261210,
) -> dict[str, Any]:
    """単一採点ファイルについて、数え直した ③ (定型L1=S=0, n=300)、元の ③ (定型L1除外, n=230)、
    定型70件の S 付与率、および（シート提供時）ユーザー判定 A1_only に対する S 付与率を計算する。"""
    g_map = v0s._load_existing_jsonl_keys(jsonl_path)
    y_new, p_new = [], []
    y_orig, p_orig = [], []
    n_ok = 0
    n_fail = 0
    f70_ok = 0
    f70_s = 0
    f70_a1 = 0
    user_a1_n = 0
    user_a1_s = 0
    total_sec = 0.0

    for row in gold_df.to_dict("records"):
        rec = g_map.get(str(row["key"]))
        if not rec:
            continue
        total_sec += float(rec.get("elapsed_sec") or 0.0)
        cons = int(row["consensus"])
        is_f = bool(row["is_formulaic_l1"])
        yt_new = 0 if (cons == 0 or is_f) else 1
        yt_orig = int(cons >= 1)
        rid = str(row["id"])
        if rec.get("parse_ok") and isinstance(rec.get("parsed"), dict):
            n_ok += 1
            p = rec["parsed"]
            s15 = int(any(int(p[f"s{i}"]) == 1 for i in range(1, 6)))
            y_new.append(yt_new)
            p_new.append(s15)
            if not is_f:
                y_orig.append(yt_orig)
                p_orig.append(s15)
            else:
                f70_ok += 1
                f70_s += s15
                f70_a1 += int(p.get("a1", 0) == 1)
            if a1_only_ids is not None and rid in a1_only_ids:
                user_a1_n += 1
                user_a1_s += s15
        else:
            n_fail += 1
            y_new.append(yt_new)
            p_new.append(1 - yt_new)
            if not is_f:
                y_orig.append(yt_orig)
                p_orig.append(1 - yt_orig)

    k_new, k_new_lo, k_new_hi = v0s.bootstrap_kappa_ci(
        np.array(y_new, dtype=int),
        np.array(p_new, dtype=int),
        n_boot=n_boot,
        seed=seed + 20,
    )
    k_orig, k_orig_lo, k_orig_hi = v0s.bootstrap_kappa_ci(
        np.array(y_orig, dtype=int),
        np.array(p_orig, dtype=int),
        n_boot=n_boot,
        seed=seed + 3,
    )
    n_att = n_ok + n_fail
    iph = (n_att / total_sec * 3600.0) if total_sec > 0 else 0.0
    out: dict[str, Any] = {
        "n_attempted": n_att,
        "n_parse_ok": n_ok,
        "n_parse_fail": n_fail,
        "json_fail_rate": round(n_fail / n_att, 4) if n_att else float("nan"),
        "new_kappa3_formL1_as_S0_n300": round(k_new, 4),
        "new_kappa3_ci95": f"[{k_new_lo:.4f}, {k_new_hi:.4f}]",
        "orig_kappa3_excl70_n230": round(k_orig, 4),
        "orig_kappa3_ci95": f"[{k_orig_lo:.4f}, {k_orig_hi:.4f}]",
        "formulaic70_s_count": f70_s,
        "formulaic70_s_rate": round(f70_s / f70_ok, 4) if f70_ok else float("nan"),
        "formulaic70_a1_rate": round(f70_a1 / f70_ok, 4) if f70_ok else float("nan"),
        "items_per_hour": round(iph, 1),
    }
    if a1_only_ids is not None:
        rate_u = (user_a1_s / user_a1_n) if user_a1_n else float("nan")
        out["user_a1_only_n"] = user_a1_n
        out["user_a1_only_s_count"] = user_a1_s
        out["user_a1_only_s_rate"] = round(rate_u, 4) if user_a1_n else float("nan")
        out["passes_30pct_a1_gate"] = bool(rate_u <= 0.30) if user_a1_n else None
    return out


def summarize_v4_2_comparison(
    cfg: dict[str, Any],
    run_dir: Path,
    v4_1_run_dir: Path,
    *,
    settings: list[str],
    config_path: Path,
    config_hash: str,
    run_id: str,
    review_sheet_path: Path | None = None,
    dry_run: bool = False,
) -> pd.DataFrame:
    """v4.1 と v4.2 の並列表（新 ③ / 元 ③ / k1_needed κ / 失敗数 / 定型 70 件 S 率）を出力する。"""
    seed = int(cfg["data"]["seed"])
    n_boot = int(cfg["analysis"]["bootstrap_n"])
    gold_df, gold_hashes = v0s.load_gold300_tasks(cfg)
    gold_df = gold_df.copy()
    gold_df["is_formulaic_l1"] = [
        v0s.is_formulaic_level1_item(int(r["consensus"]), str(r["response"]))
        for r in gold_df.to_dict("records")
    ]

    # k1_needed κ マップ（v4.1 Phase A 集計から取得）
    needed_csv = v4_1_run_dir / "derived" / "needed_agreement.csv"
    k1_kappa_map: dict[str, float] = {}
    if needed_csv.exists():
        ndf = pd.read_csv(needed_csv)
        for r in ndf[ndf["needed_field"] == "k1_needed"].to_dict("records"):
            k1_kappa_map[str(r["setting"])] = float(r["kappa_vs_claude"])

    a1_only_ids: set[str] | None = None
    if review_sheet_path is not None and review_sheet_path.exists():
        rdf = pd.read_csv(review_sheet_path)
        if "v2_judgment" in rdf.columns:
            filled = rdf[
                rdf["v2_judgment"].notna()
                & (rdf["v2_judgment"].astype(str).str.strip() != "")
            ]
            if len(filled) > 0:
                a1_only_ids = {
                    str(r["id"])
                    for r in filled.to_dict("records")
                    if str(r["v2_judgment"]).strip().lower()
                    in ("a1_only", "a1", "a1だけ")
                }

    rows: list[dict[str, Any]] = []
    # 参考 Claude (v4.1 のまま・再採点なし)
    cl_p = v4_1_run_dir / "raw" / "judge_claude_sonnet_5_5_v4_1_gold300.jsonl"
    if cl_p.exists():
        m = evaluate_gold300_file(
            gold_df, cl_p, a1_only_ids=a1_only_ids, n_boot=n_boot, seed=seed
        )
        rows.append(
            {
                "setting": "claude_sonnet_5_5 (ref)",
                "rubric": "v4.1 (再採点なし: $2.50上限回避)",
                "batch_size_used": 1,
                "k1_needed_kappa": None,
                **m,
            }
        )

    for s_name in settings:
        p41 = v4_1_run_dir / "raw" / f"judge_{s_name}_gold300_self_needed.jsonl"
        m41_p = v4_1_run_dir / "raw" / f"judge_{s_name}_meta.json"
        b41 = (
            json.loads(m41_p.read_text(encoding="utf-8")).get("batch_size", 16)
            if m41_p.exists()
            else 16
        )
        if p41.exists():
            m = evaluate_gold300_file(
                gold_df, p41, a1_only_ids=a1_only_ids, n_boot=n_boot, seed=seed
            )
            rows.append(
                {
                    "setting": s_name,
                    "rubric": "v4.1",
                    "batch_size_used": b41,
                    "k1_needed_kappa": k1_kappa_map.get(s_name),
                    **m,
                }
            )
        p42 = run_dir / "raw" / f"judge_v4_2_{s_name}_gold300_self_needed.jsonl"
        m42_p = run_dir / "raw" / f"judge_v4_2_{s_name}_meta.json"
        b42 = (
            json.loads(m42_p.read_text(encoding="utf-8")).get("batch_size", 128)
            if m42_p.exists()
            else 128
        )
        if p42.exists():
            m = evaluate_gold300_file(
                gold_df, p42, a1_only_ids=a1_only_ids, n_boot=n_boot, seed=seed
            )
            rows.append(
                {
                    "setting": s_name,
                    "rubric": "v4.2",
                    "batch_size_used": b42,
                    "k1_needed_kappa": k1_kappa_map.get(s_name),
                    **m,
                }
            )

    comp_df = pd.DataFrame(rows)
    out_csv = run_dir / "derived" / "v4_1_vs_v4_2_comparison.csv"
    comp_df.to_csv(out_csv, index=False)

    rubric_path = common.resolve_repo_path(cfg["paths"]["judge_rubric_v4_2_path"])
    rubric_sha = common.sha256_file(rubric_path)
    _, slurm_path, slurm_sha = v0s.load_slurm_fairshare_policy(cfg)

    prov = {
        "run_id": run_id,
        "rubric_v4_2_path": str(rubric_path),
        "rubric_v4_2_sha256": rubric_sha,
        "v4_1_run_dir": str(v4_1_run_dir),
        "slurm_fairshare_config_path": slurm_path,
        "slurm_fairshare_config_sha256": slurm_sha,
        "gold_hashes": gold_hashes,
        "settings": settings,
        "claude_v4_1_unchanged_reason": "承認1の累計上限 $2.50 に対し既に $2.2746 使用済みであり、再採点すると上限を超えるため v4.1 のままとする。",
        "reuse_300_limitation_note": "同じ 300 件を選定に 2 回使用している（v4.1 選定 → v4.2 再選定）。報告書の限界章にも記載する。",
        "review_sheet_used": str(review_sheet_path) if review_sheet_path else None,
        "user_a1_only_count": len(a1_only_ids) if a1_only_ids is not None else None,
        "dry_run": dry_run,
    }
    (run_dir / "derived" / "provenance.json").write_text(
        json.dumps(prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    readme_path = common.write_run_readme(
        run_dir,
        step="StageV0s_rejudge_rubric_v4_2",
        purpose=(
            "rubric v4.2（定義 v2 B.4・B.5 の原文例のみで A1/S1 境界指示を強化）による 300 件再採点 "
            "（gpt_oss_low / qwen38_nothink, self_needed）および v4.1 との並列表集計。"
        ),
        command=" ".join([sys.executable, *sys.argv]),
        config_path=config_path,
        config_hash=config_hash,
        run_id=run_id,
        dry_run=dry_run,
        extra={
            "rubric_v4_2_sha256": rubric_sha,
            "comparison_csv": str(out_csv),
            "claude_note": prov["claude_v4_1_unchanged_reason"],
            "limitation_note": prov["reuse_300_limitation_note"],
        },
    )
    if len(comp_df) > 0:
        with readme_path.open("a", encoding="utf-8") as f:
            f.write(
                "\n## v4.1 対 v4.2 比較表（数え直した ③ / 元の ③ / 定型 70 件 S 付与率）\n\n"
            )
            f.write(v0s._df_to_markdown(comp_df) + "\n")
    return comp_df


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage V0-s: rubric v4.2 による 300 件再採点（self_needed）と比較集計"
    )
    common.add_common_args(parser)
    parser.set_defaults(config=str(DEFAULT_V2_CONFIG))
    parser.add_argument("--mode", choices=["judge", "summarize", "all"], required=True)
    parser.add_argument(
        "--settings",
        nargs="+",
        default=["gpt_oss_low", "qwen38_nothink"],
    )
    parser.add_argument(
        "--v4-1-run-dir",
        type=Path,
        default=DEFAULT_V4_1_RUN_DIR,
    )
    parser.add_argument("--review-sheet", type=Path, default=None)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--max-num-seqs", type=int, default=None)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.90)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)

    common.configure_logging(args.verbose)
    common.verify_venv(strict=False)
    cfg, cfg_hash = common.load_config(args.config)
    config_path = common.resolve_repo_path(args.config)

    run_id = args.run_id or "stageV0s_20261211_rubric_v4_2_rejudge"
    results_root = common.resolve_repo_path(cfg["paths"]["results_root"])
    run_dir = results_root / run_id
    if args.resume and run_dir.exists():
        (run_dir / "raw").mkdir(parents=True, exist_ok=True)
        (run_dir / "derived").mkdir(parents=True, exist_ok=True)
    else:
        run_dir, run_id = common.make_run_dir(
            cfg, "stageV0s_rejudge_v4_2", run_id, dry_run=args.dry_run
        )

    if args.mode in ("judge", "all"):
        for s_name in args.settings:
            run_rejudge_v4_2_setting(
                cfg,
                run_dir,
                args.v4_1_run_dir,
                s_name,
                batch_size=args.batch_size,
                max_num_seqs=args.max_num_seqs,
                gpu_memory_utilization=args.gpu_memory_utilization,
                dry_run=args.dry_run,
            )

    if args.mode in ("summarize", "all"):
        summarize_v4_2_comparison(
            cfg,
            run_dir,
            args.v4_1_run_dir,
            settings=args.settings,
            config_path=config_path,
            config_hash=cfg_hash,
            run_id=run_id,
            review_sheet_path=args.review_sheet,
            dry_run=args.dry_run,
        )

    common.logger.info("Stage V0-s v4.2 再採点 (%s) 完了: %s", args.mode, run_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
