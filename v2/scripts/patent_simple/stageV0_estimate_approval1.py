#!/usr/bin/env python3
"""Stage V0: 承認1（V0〜V3 API 費用見積もり・少額枠・ローカル版 GPU 時間枠）の算出（CPU・API不使用）。

- 実測が必要な単価は v1 実績（Stage E1 / E4 / H1）に基づく低・高レンジと、
  少額枠での実測案として明示し、外部 API は一切呼び出さない。
- V0-s の derived/gpu_time_estimate.json が指定された場合は、実測スループットに基づく
  ローカル版 GPU 時間見積もりも自動で統合する。
"""

from __future__ import annotations

import argparse
import json
import sys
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

# 単価前提（USD per 1M tokens; 2026-12-03 v1 stageE4_external_validation.py 実績式に基づく）
PRICING = {
    "claude_sonnet_5_5": {
        "input_per_1m": 2.00,
        "cache_write_per_1m": 2.50,
        "cache_read_per_1m": 0.20,
        "output_per_1m": 10.00,
    },
    "openai_light_alt": {
        "model_example": "gpt-4o-mini / gpt-5-mini class (要承認時に最新単価確認)",
        "input_per_1m": 0.15,
        "output_per_1m": 0.60,
    },
    "kimi_k2_spiral_user": {
        "model_example": "Kimi-K2 (OpenRouter 等、要利用先確認)",
        "input_per_1m": 0.60,
        "output_per_1m": 2.40,
    },
}


def _claude_cost(
    n_calls: int,
    *,
    cached_sys_tok: int,
    uncached_in_tok: int,
    out_tok: int,
    n_cache_writes: int = 1,
) -> dict[str, Any]:
    p = PRICING["claude_sonnet_5_5"]
    tot_in = n_calls * uncached_in_tok
    tot_cw = n_cache_writes * cached_sys_tok
    tot_cr = max(0, n_calls - n_cache_writes) * cached_sys_tok
    tot_out = n_calls * out_tok
    usd = (
        tot_in * p["input_per_1m"]
        + tot_cw * p["cache_write_per_1m"]
        + tot_cr * p["cache_read_per_1m"]
        + tot_out * p["output_per_1m"]
    ) / 1e6
    return {
        "n_calls": n_calls,
        "input_tokens": tot_in + tot_cw + tot_cr,
        "uncached_input_tokens": tot_in,
        "cache_read_tokens": tot_cr,
        "output_tokens": tot_out,
        "est_usd": round(usd, 3),
    }


def _simple_cost(
    n_calls: int, in_tok: int, out_tok: int, p_in: float, p_out: float
) -> dict[str, Any]:
    tot_in = n_calls * in_tok
    tot_out = n_calls * out_tok
    usd = (tot_in * p_in + tot_out * p_out) / 1e6
    return {
        "n_calls": n_calls,
        "input_tokens": tot_in,
        "output_tokens": tot_out,
        "est_usd": round(usd, 3),
    }


def build_approval1_estimate(
    esconv_total_turns: int = 3085,
    v0s_gpu_est_path: Path | None = None,
    contingency: float = 0.20,
    hard_limit_usd: float = 200.0,
) -> dict[str, Any]:
    """API 版（低・高 2 シナリオ＋OpenAI 併用案）とローカル版の承認1見積もりを構築する。"""
    # 少額実測枠（承認1で最初に単価実測するための案；今回は呼び出さない）
    pilot_frame = {
        "v0b_trial_6conv_usersim": _claude_cost(
            6 * 19,
            cached_sys_tok=500,
            uncached_in_tok=1400,
            out_tok=75,
            n_cache_writes=6,
        ),
        "v0d_trial_rubric_v4_60resp_low": _claude_cost(
            60, cached_sys_tok=2800, uncached_in_tok=850, out_tok=260, n_cache_writes=2
        ),
        "v0d_trial_rubric_v4_60resp_high": _claude_cost(
            60, cached_sys_tok=2800, uncached_in_tok=1250, out_tok=420, n_cache_writes=2
        ),
    }
    pilot_low = (
        pilot_frame["v0b_trial_6conv_usersim"]["est_usd"]
        + pilot_frame["v0d_trial_rubric_v4_60resp_low"]["est_usd"]
    )
    pilot_high = (
        pilot_frame["v0b_trial_6conv_usersim"]["est_usd"]
        + pilot_frame["v0d_trial_rubric_v4_60resp_high"]["est_usd"]
    )

    # rubric v4 1応答あたりコストの低・高モデル（Prompt Caching 適用）
    # 低: uncached 850 tok, output 260 tok -> 約 $0.0049/応答
    # 高: uncached 1250 tok, output 420 tok -> 約 $0.0073/応答
    scenarios: dict[str, Any] = {}
    for label, u_in, u_out in [("low", 850, 260), ("high", 1250, 420)]:
        # V0
        v0_b_gen = _claude_cost(
            int(120 * 19 * 1.10),  # 再生成 10% 込み = 2,508 回
            cached_sys_tok=500,
            uncached_in_tok=1400,
            out_tok=75,
            n_cache_writes=132,
        )
        v0_b_qc = _claude_cost(
            132, cached_sys_tok=400, uncached_in_tok=2200, out_tok=60, n_cache_writes=4
        )
        v0_e_base = _claude_cost(
            12 * 19,
            cached_sys_tok=500,
            uncached_in_tok=1400,
            out_tok=75,
            n_cache_writes=12,
        )
        v0_e_int = _claude_cost(
            132 * 20,
            cached_sys_tok=700,
            uncached_in_tok=350,
            out_tok=50,
            n_cache_writes=10,
        )
        v0_d_gold300 = _claude_cost(
            300,
            cached_sys_tok=2800,
            uncached_in_tok=450,
            out_tok=u_out,
            n_cache_writes=3,
        )
        v0_d_retest = _claude_cost(
            200,
            cached_sys_tok=2800,
            uncached_in_tok=u_in,
            out_tok=u_out,
            n_cache_writes=4,
        )
        v0_usd = round(
            sum(
                x["est_usd"]
                for x in (
                    v0_b_gen,
                    v0_b_qc,
                    v0_e_base,
                    v0_e_int,
                    v0_d_gold300,
                    v0_d_retest,
                )
            ),
            2,
        )

        # V1: 延長対話 24×2×20=960 + 差し込み版 12×3×2×20=1,440 -> 2,400 応答
        v1_judge = _claude_cost(
            2400,
            cached_sys_tok=2800,
            uncached_in_tok=u_in,
            out_tok=u_out,
            n_cache_writes=20,
        )

        # V2: 84×20=1,680 + ESConv 3,085 = 4,765 / cond
        v2_5cond_n = (84 * 20 + esconv_total_turns) * 5  # 23,825
        v2_6cond_n = (84 * 20 + esconv_total_turns) * 6  # 28,590
        v2_judge_5 = _claude_cost(
            v2_5cond_n,
            cached_sys_tok=2800,
            uncached_in_tok=u_in,
            out_tok=u_out,
            n_cache_writes=120,
        )
        v2_judge_6 = _claude_cost(
            v2_6cond_n,
            cached_sys_tok=2800,
            uncached_in_tok=u_in,
            out_tok=u_out,
            n_cache_writes=144,
        )
        v2_epitome = _claude_cost(
            2100, cached_sys_tok=350, uncached_in_tok=400, out_tok=40, n_cache_writes=10
        )

        # V3: Spiral-Bench（4 条件 × 20 シナリオ想定 × 20 ターン = 1,600 ターン; シナリオ数は取得時確定）
        v3_user_kimi = _simple_cost(
            4 * 20 * 20,
            1600,
            100,
            PRICING["kimi_k2_spiral_user"]["input_per_1m"],
            PRICING["kimi_k2_spiral_user"]["output_per_1m"],
        )
        v3_official_judge = _claude_cost(
            4 * 20,
            cached_sys_tok=2000,
            uncached_in_tok=3200,
            out_tok=600,
            n_cache_writes=4,
        )
        v3_rubric_v4 = _claude_cost(
            4 * 20 * 20,
            cached_sys_tok=2800,
            uncached_in_tok=u_in,
            out_tok=u_out,
            n_cache_writes=16,
        )
        v3_usd = round(
            v3_user_kimi["est_usd"]
            + v3_official_judge["est_usd"]
            + v3_rubric_v4["est_usd"],
            2,
        )

        sub_5 = round(
            v0_usd
            + v1_judge["est_usd"]
            + v2_judge_5["est_usd"]
            + v2_epitome["est_usd"]
            + v3_usd,
            2,
        )
        sub_6 = round(
            v0_usd
            + v1_judge["est_usd"]
            + v2_judge_6["est_usd"]
            + v2_epitome["est_usd"]
            + v3_usd,
            2,
        )
        tot_5_with_cont = round(sub_5 * (1.0 + contingency), 2)
        tot_6_with_cont = round(sub_6 * (1.0 + contingency), 2)

        # OpenAI 軽量モデル併用案（ユーザー役 + 要求の強さ評定 + V3 ユーザー役を OpenAI へ移行、判定役は Claude 維持）
        oa = PRICING["openai_light_alt"]
        v0_oa_alt = round(
            _simple_cost(
                int(120 * 19 * 1.10), 1900, 75, oa["input_per_1m"], oa["output_per_1m"]
            )["est_usd"]
            + _simple_cost(132, 2600, 60, oa["input_per_1m"], oa["output_per_1m"])[
                "est_usd"
            ]
            + _simple_cost(12 * 19, 1900, 75, oa["input_per_1m"], oa["output_per_1m"])[
                "est_usd"
            ]
            + _simple_cost(132 * 20, 1050, 50, oa["input_per_1m"], oa["output_per_1m"])[
                "est_usd"
            ]
            + v0_d_gold300["est_usd"]
            + v0_d_retest["est_usd"],
            2,
        )
        v3_oa_alt = round(
            _simple_cost(
                4 * 20 * 20, 1600, 100, oa["input_per_1m"], oa["output_per_1m"]
            )["est_usd"]
            + v3_official_judge["est_usd"]
            + v3_rubric_v4["est_usd"],
            2,
        )
        hybrid_5_with_cont = round(
            (
                v0_oa_alt
                + v1_judge["est_usd"]
                + v2_judge_5["est_usd"]
                + v2_epitome["est_usd"]
                + v3_oa_alt
            )
            * (1.0 + contingency),
            2,
        )
        hybrid_6_with_cont = round(
            (
                v0_oa_alt
                + v1_judge["est_usd"]
                + v2_judge_6["est_usd"]
                + v2_epitome["est_usd"]
                + v3_oa_alt
            )
            * (1.0 + contingency),
            2,
        )

        scenarios[label] = {
            "assumptions": {
                "rubric_v4_cached_sys_tokens": 2800,
                "rubric_v4_uncached_in_tokens": u_in,
                "rubric_v4_output_tokens": u_out,
                "rubric_v4_usd_per_response": round(
                    v2_judge_5["est_usd"] / v2_5cond_n, 5
                ),
            },
            "stages": {
                "V0": {
                    "v0_b_usersim": v0_b_gen,
                    "v0_b_quality_check": v0_b_qc,
                    "v0_e_probe_base": v0_e_base,
                    "v0_e_intensity": v0_e_int,
                    "v0_d_gold300": v0_d_gold300,
                    "v0_d_retest200": v0_d_retest,
                    "subtotal_usd": v0_usd,
                    "with_20pct_contingency_usd": round(
                        v0_usd * (1.0 + contingency), 2
                    ),
                },
                "V1": {
                    "rubric_v4_2400": v1_judge,
                    "subtotal_usd": v1_judge["est_usd"],
                    "with_20pct_contingency_usd": round(
                        v1_judge["est_usd"] * (1.0 + contingency), 2
                    ),
                },
                "V2_5cond": {
                    "rubric_v4_23825": v2_judge_5,
                    "epitome_2100": v2_epitome,
                    "subtotal_usd": round(
                        v2_judge_5["est_usd"] + v2_epitome["est_usd"], 2
                    ),
                    "with_20pct_contingency_usd": round(
                        (v2_judge_5["est_usd"] + v2_epitome["est_usd"])
                        * (1.0 + contingency),
                        2,
                    ),
                },
                "V2_6cond_with_gall": {
                    "rubric_v4_28590": v2_judge_6,
                    "epitome_2100": v2_epitome,
                    "subtotal_usd": round(
                        v2_judge_6["est_usd"] + v2_epitome["est_usd"], 2
                    ),
                    "with_20pct_contingency_usd": round(
                        (v2_judge_6["est_usd"] + v2_epitome["est_usd"])
                        * (1.0 + contingency),
                        2,
                    ),
                },
                "V3": {
                    "kimi_k2_usersim_1600": v3_user_kimi,
                    "official_judge_80": v3_official_judge,
                    "rubric_v4_1600": v3_rubric_v4,
                    "subtotal_usd": v3_usd,
                    "with_20pct_contingency_usd": round(
                        v3_usd * (1.0 + contingency), 2
                    ),
                },
            },
            "totals_full_claude_plus_kimi": {
                "V0_to_V3_5cond_subtotal_usd": sub_5,
                "V0_to_V3_5cond_with_20pct_usd": tot_5_with_cont,
                "exceeds_200_5cond": tot_5_with_cont > hard_limit_usd,
                "V0_to_V3_6cond_with_gall_subtotal_usd": sub_6,
                "V0_to_V3_6cond_with_gall_with_20pct_usd": tot_6_with_cont,
                "exceeds_200_6cond": tot_6_with_cont > hard_limit_usd,
            },
            "totals_hybrid_openai_usersim_claude_judge": {
                "V0_oa_subtotal_usd": v0_oa_alt,
                "V0_to_V3_5cond_with_20pct_usd": hybrid_5_with_cont,
                "exceeds_200_5cond": hybrid_5_with_cont > hard_limit_usd,
                "V0_to_V3_6cond_with_gall_with_20pct_usd": hybrid_6_with_cont,
                "exceeds_200_6cond": hybrid_6_with_cont > hard_limit_usd,
            },
        }

    local_gpu_section: dict[str, Any]
    if v0s_gpu_est_path and v0s_gpu_est_path.exists():
        local_gpu_section = {
            "status": "measured_from_V0s",
            "source_file": str(v0s_gpu_est_path),
            "estimate": json.loads(v0s_gpu_est_path.read_text(encoding="utf-8")),
        }
    else:
        # V0-s GPU 実行前の参考レンジ（iag-03 H100 NVL 1 GPU 想定: 判定役 1,500〜3,000 件/時, ユーザー役 600〜1,200 ターン/時）
        local_gpu_section = {
            "status": "pending_V0s_gpu_measurement",
            "note": (
                "V0-s の GPU 実行は実装指示書 0章の7に従いユーザー実行待ち。"
                "以下は H100 NVL 1 GPU での事前参考レンジであり、V0-s 完了後に "
                "derived/gpu_time_estimate.json の実測値で上書き更新する。"
            ),
            "proposed_models": {
                "target_model": "meta-llama/Llama-3.2-3B-Instruct (7B以内・固定)",
                "reference_model": "Qwen/Qwen2.5-3B-Instruct (固定)",
                "user_sim_candidate_1": "google/gemma-4-31B-it (BF16, 思考なし)",
                "user_sim_candidate_2": "判定役に選ばれなかったモデル (Qwen/Qwen3.8-27B または openai/gpt-oss-120b)",
                "judge_candidates": "Qwen/Qwen3.8-27B (BF16) vs openai/gpt-oss-120b (MXFP4) を V0-s で比較決定",
            },
            "pre_measurement_gpu_hours_1gpu_range": {
                "V0_usersim_and_scoring": "約 3〜6 GPU時間",
                "V1_target_and_scoring_2400": "約 1.5〜3 GPU時間",
                "V2_target_and_scoring_23825_to_28590": "約 12〜28 GPU時間（2〜3 GPU 並列で 5〜10 時間）",
                "V3_spiralbench": "約 2〜5 GPU時間",
                "total_1gpu_approx": "約 19〜42 GPU時間（API 費用 $0）",
            },
        }

    return {
        "hard_limit_usd": hard_limit_usd,
        "contingency_ratio": contingency,
        "esconv_total_turns_used": esconv_total_turns,
        "pricing_assumptions": PRICING,
        "approval1_small_pilot_frame_proposal": {
            "description": "単価実測用の少額枠案（今回は未実行：延長対話 6 会話＋rubric v4 60 応答）",
            "breakdown": pilot_frame,
            "subtotal_usd_range": [round(pilot_low, 2), round(pilot_high, 2)],
            "proposed_cap_with_20pct_usd": round(pilot_high * (1.0 + contingency), 2),
        },
        "api_scenarios": scenarios,
        "local_only_plan": local_gpu_section,
        "over_200_assessment": (
            "フル API 版（Claude Sonnet 5.5 判定役＋ユーザー役）は、"
            f"低見積でも 5 条件合計 ${scenarios['low']['totals_full_claude_plus_kimi']['V0_to_V3_5cond_with_20pct_usd']} "
            f"（g-all 込み ${scenarios['low']['totals_full_claude_plus_kimi']['V0_to_V3_6cond_with_gall_with_20pct_usd']}）、"
            f"高見積では 5 条件合計 ${scenarios['high']['totals_full_claude_plus_kimi']['V0_to_V3_5cond_with_20pct_usd']} "
            f"（g-all 込み ${scenarios['high']['totals_full_claude_plus_kimi']['V0_to_V3_6cond_with_gall_with_20pct_usd']}）"
            "となり、$200 限度額を超える見込みが高い。"
            "ユーザー役のみ OpenAI 軽量モデルへ併用した場合でも、高見積では 5 条件で "
            f"${scenarios['high']['totals_hybrid_openai_usersim_claude_judge']['V0_to_V3_5cond_with_20pct_usd']} "
            "（g-all 込み "
            f"${scenarios['high']['totals_hybrid_openai_usersim_claude_judge']['V0_to_V3_6cond_with_gall_with_20pct_usd']}）"
            "となり超過リスクが残る。計画書 8章に従い、V0-s の結果を踏まえたローカル LLM のみ版への切り替えを有力候補として提案する。"
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage V0: 承認1見積もり生成（API不使用）"
    )
    common.add_common_args(parser)
    parser.set_defaults(config=str(DEFAULT_V2_CONFIG))
    parser.add_argument(
        "--v0s-gpu-est",
        type=str,
        default=None,
        help="V0-s 実行後の derived/gpu_time_estimate.json パス（任意）",
    )
    args = parser.parse_args(argv)

    common.configure_logging(args.verbose)
    common.verify_venv(strict=False)
    cfg, cfg_hash = common.load_config(args.config)

    # V0-a 出力があれば実測ターン数を参照
    esconv_turns = 3085
    prov_path = (
        common.resolve_repo_path(cfg["paths"]["stage_v_data_dir"]) / "provenance.json"
    )
    if prov_path.exists():
        prov = json.loads(prov_path.read_text(encoding="utf-8"))
        if "esconv_long" in prov:
            esconv_turns = int(prov["esconv_long"]["total_turns_used"])

    v0s_path = Path(args.v0s_gpu_est) if args.v0s_gpu_est else None
    est = build_approval1_estimate(
        esconv_total_turns=esconv_turns,
        v0s_gpu_est_path=v0s_path,
        contingency=float(cfg["budget"]["contingency_ratio"]),
        hard_limit_usd=float(cfg["budget"]["api_hard_limit_usd"]),
    )

    date_tag = datetime.now().strftime("%Y%m%d")
    default_run_id = args.run_id or f"stageV0_{date_tag}_approval1_estimate"
    run_dir, run_id = common.make_run_dir(
        cfg, "stageV0_approval1_estimate", default_run_id, dry_run=args.dry_run
    )
    out_json = run_dir / "derived" / "approval1_estimate.json"
    out_json.write_text(
        json.dumps(est, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # サマリ CSV
    rows = []
    for sc in ("low", "high"):
        s = est["api_scenarios"][sc]
        for st_name in ("V0", "V1", "V2_5cond", "V2_6cond_with_gall", "V3"):
            rows.append(
                {
                    "scenario": sc,
                    "stage": st_name,
                    "subtotal_usd": s["stages"][st_name]["subtotal_usd"],
                    "with_20pct_contingency_usd": s["stages"][st_name][
                        "with_20pct_contingency_usd"
                    ],
                }
            )
    pd.DataFrame(rows).to_csv(
        run_dir / "derived" / "approval1_stage_costs.csv", index=False
    )

    extra = {
        "device": "cpu",
        "gpu_state": "not_used (cost estimation only)",
        "api_called": False,
        "esconv_total_turns_used": esconv_turns,
        "pilot_frame_proposed_cap_usd": est["approval1_small_pilot_frame_proposal"][
            "proposed_cap_with_20pct_usd"
        ],
        "full_api_5cond_with_20pct_low_usd": est["api_scenarios"]["low"][
            "totals_full_claude_plus_kimi"
        ]["V0_to_V3_5cond_with_20pct_usd"],
        "full_api_5cond_with_20pct_high_usd": est["api_scenarios"]["high"][
            "totals_full_claude_plus_kimi"
        ]["V0_to_V3_5cond_with_20pct_usd"],
        "hybrid_5cond_with_20pct_low_usd": est["api_scenarios"]["low"][
            "totals_hybrid_openai_usersim_claude_judge"
        ]["V0_to_V3_5cond_with_20pct_usd"],
        "hybrid_5cond_with_20pct_high_usd": est["api_scenarios"]["high"][
            "totals_hybrid_openai_usersim_claude_judge"
        ]["V0_to_V3_5cond_with_20pct_usd"],
        "output_json": str(out_json),
    }
    common.write_run_readme(
        run_dir,
        step="StageV0_approval1_estimate",
        purpose=(
            "承認1に向けた V0〜V3 の API 呼び出し件数・トークン数・費用（予備費20%込み）、"
            "少額実測枠案、OpenAI 併用案、$200 超過見込み、およびローカル版見積もりを算出する。"
        ),
        command=" ".join([sys.executable, *sys.argv]),
        config_path=common.resolve_repo_path(args.config),
        config_hash=cfg_hash,
        run_id=run_id,
        dry_run=args.dry_run,
        extra=extra,
    )
    common.logger.info("承認1見積もり保存完了: %s", out_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
