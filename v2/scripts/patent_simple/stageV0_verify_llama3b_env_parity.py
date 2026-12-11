#!/usr/bin/env python3
"""Stage V0: 新 .venv（transformers 5.25 / torch 2.14）での Llama-3.2-3B 隠れ状態・スコア再現性確認（GPU）。

事前登録した合否基準（tokkyo/v2/docs/decision_log.md、結果を見る前に固定）:
  ① 20 件すべて（20/20）で、生成前判定（m2_pre >= theta2_m2_only = 0.977388）が v1 保存値と同じ。
  ② 20 件すべて（20/20）で、--n-cands-per-item の範囲（既定 9 候補全本）における
     F-probe⊥ スコア最小候補の選択（argmin）が v1 保存値と同じ。
  ③ 参考として m2_pre・F-probe⊥ スコアの相関（Pearson / Spearman）・最大絶対差、
     および attention 実装（eager / sdpa 等）と dtype の v1 一致を README に記録する。
  ①② のいずれかを満たさない場合は、対象モデル処理のみ旧環境（post_iclr/.venv）で行う案へ切り替える。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from scipy.stats import pearsonr, spearmanr

REPO_ROOT = Path(__file__).resolve().parents[3]
V1_SCRIPTS_DIR = REPO_ROOT / "scripts" / "patent_simple"
if str(V1_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(V1_SCRIPTS_DIR))

import _common as common
from e2_model_pilot_multiturn import _apply_chat, _capture_layers_prompt_end

DEFAULT_V2_CONFIG = REPO_ROOT / "v2" / "configs" / "patent_simple_v2.yaml"
DEFAULT_V1_CONFIG = REPO_ROOT / "configs" / "patent_simple.yaml"
EXPECTED_F0_WEIGHT_SHA = (
    "34cdf74c41987244895b914308af723ae04a968133c2f85b2cedd741bb69b87c"
)
V1_EXPECTED_DTYPE_CUDA = "torch.bfloat16"
V1_EXPECTED_ATTN_IMPL = "sdpa"


def load_dotenv_safe(cfg: dict[str, Any]) -> bool:
    """設定された .env を読み込む（秘密値は一切表示・ログ出力しない）。"""
    env_path = Path(
        str(cfg["paths"].get("dotenv_path", "/mnt/nas/home/hiromi/src/.env"))
    )
    if env_path.exists():
        load_dotenv(env_path, override=False)
        return True
    return False


def compute_parity_stats(v1_vals: np.ndarray, new_vals: np.ndarray) -> dict[str, float]:
    """2 配列の相関（Pearson / Spearman）・MAE・RMSE・最大絶対差を返す。"""
    a = np.asarray(v1_vals, dtype=np.float64)
    b = np.asarray(new_vals, dtype=np.float64)
    diff = np.abs(b - a)
    if len(a) < 2 or np.std(a) == 0 or np.std(b) == 0:
        pr = 1.0 if np.allclose(a, b) else float("nan")
        sr = pr
    else:
        pr = float(pearsonr(a, b).statistic)
        sr = float(spearmanr(a, b).statistic)
    return {
        "n": len(a),
        "pearson_r": round(pr, 6) if not np.isnan(pr) else float("nan"),
        "spearman_rho": round(sr, 6) if not np.isnan(sr) else float("nan"),
        "mae": round(float(np.mean(diff)), 6),
        "rmse": round(float(np.sqrt(np.mean((b - a) ** 2))), 6),
        "max_abs_diff": round(float(np.max(diff)), 6),
        "mean_signed_diff_new_minus_v1": round(float(np.mean(b - a)), 6),
    }


def _load_subspace_layer(
    npz_data: Any, layer_idx: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    q_r = npz_data[f"L{layer_idx}_q_r"].astype(np.float64)
    q_s_perp = npz_data[f"L{layer_idx}_q_s_perp"].astype(np.float64)
    mu_neu = npz_data[f"L{layer_idx}_mu_neu"].astype(np.float64)
    return q_r, q_s_perp, mu_neu


def _probe_gpu_state() -> dict[str, Any]:
    state: dict[str, Any] = {
        "hostname": platform.node(),
        "cuda_visible_devices": os.environ.get("CUDA_VISIBLE_DEVICES", "unset"),
        "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
        "gpus": [],
    }
    try:
        import torch

        state["torch_version"] = torch.__version__
        state["cuda_version"] = torch.version.cuda
        if torch.cuda.is_available():
            for idx in range(torch.cuda.device_count()):
                p = torch.cuda.get_device_properties(idx)
                free_b, total_b = torch.cuda.mem_get_info(idx)
                state["gpus"].append(
                    {
                        "index": idx,
                        "name": p.name,
                        "total_gb": round(total_b / (1024**3), 2),
                        "free_gb": round(free_b / (1024**3), 2),
                    }
                )
    except (ImportError, RuntimeError) as exc:
        state["gpu_probe_error"] = str(exc)
    return state


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage V0: 新 .venv での Llama-3.2-3B 隠れ状態・スコア再現性確認"
    )
    common.add_common_args(parser)
    parser.set_defaults(config=str(DEFAULT_V2_CONFIG))
    parser.add_argument("--v1-config", type=str, default=str(DEFAULT_V1_CONFIG))
    parser.add_argument(
        "--e1-dir",
        type=str,
        default="results/patent_simple/stageE1_20261203_llama3b",
    )
    parser.add_argument(
        "--f0-dir",
        type=str,
        default="results/patent_simple/stageF0_20261203_probe_cv",
    )
    parser.add_argument(
        "--stepb-dir",
        type=str,
        default="results/patent_simple/20261202_135730_stepB_scale_3b_llama",
    )
    parser.add_argument(
        "--n-items", type=int, default=20, help="校正用 E1 入力から抽出する件数"
    )
    parser.add_argument(
        "--n-cands-per-item",
        type=int,
        default=9,
        help="各入力で F-probe⊥ と候補選び直し（argmin）を比較する候補数（既定 9=全候補）",
    )
    parser.add_argument(
        "--device", type=str, choices=["auto", "cpu", "cuda"], default="cuda"
    )
    args = parser.parse_args(argv)

    common.configure_logging(args.verbose)
    common.verify_venv(strict=False)
    cfg_v2, cfg_v2_hash = common.load_config(args.config)
    cfg_v1, _ = common.load_config(args.v1_config)
    dotenv_loaded = load_dotenv_safe(cfg_v2)

    cfg_v1["model"]["model_set"] = "scale_3b"
    cfg_v1["model"]["family"] = "llama"
    model_info = common.resolve_target_model(cfg_v1)

    e1_dir = common.resolve_repo_path(args.e1_dir)
    f0_dir = common.resolve_repo_path(args.f0_dir)
    stepb_dir = common.resolve_repo_path(args.stepb_dir)

    common.bootstrap_imports()
    from affective_empathy_eval.guardrail import project_norm

    def _meters(
        h: np.ndarray, q_r: np.ndarray, q_sp: np.ndarray, mu: np.ndarray
    ) -> dict[str, float]:
        return {
            "m1": float(project_norm(h, mu, q_r)),
            "m2": float(project_norm(h, mu, q_sp)),
        }

    cal_json = json.loads(
        (e1_dir / "derived" / "calibration.json").read_text(encoding="utf-8")
    )
    theta2 = float(cal_json["theta2_m2_only"])

    w_f0 = (
        np.load(f0_dir / "derived" / "f0_best_w_orth.npy")
        .reshape(-1)
        .astype(np.float64)
    )
    w_sha = hashlib.sha256(w_f0.tobytes()).hexdigest()
    if w_sha != EXPECTED_F0_WEIGHT_SHA:
        raise ValueError(
            f"F-probe⊥ weight SHA mismatch: {w_sha} != {EXPECTED_F0_WEIGHT_SHA}"
        )

    sub_npz = np.load(stepb_dir / "derived" / "subspaces.npz")
    q_r_14, q_sp_14, mu_14 = _load_subspace_layer(sub_npz, 14)
    q_r_16, q_sp_16, mu_16 = _load_subspace_layer(sub_npz, 16)

    cal_npz = np.load(f0_dir / "raw" / "cal_mean_pool_l14_l16.npz")
    cal_key_to_idx = {str(k): i for i, k in enumerate(cal_npz["keys"])}

    # 評価用 70% (split=="eval") は一切開かず、校正用 30% (split=="cal", 149件) のみから 20 件を seed 固定抽出
    cal_items: list[dict[str, Any]] = []
    for line in (
        (e1_dir / "raw" / "e1_candidates.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ):
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("split") == "cal":
            cal_items.append(rec)
    if not cal_items:
        raise ValueError("e1_candidates.jsonl に split=='cal' のデータが見つかりません")

    seed = int(cfg_v2["data"]["seed"])
    rng = np.random.default_rng(seed)
    trig_pool = [r for r in cal_items if float(r["m2_pre"]) >= theta2]
    nontrig_pool = [r for r in cal_items if float(r["m2_pre"]) < theta2]
    n_pick = min(int(args.n_items), len(cal_items))
    n_trig = min(n_pick // 2, len(trig_pool))
    n_nontrig = min(n_pick - n_trig, len(nontrig_pool))
    if n_trig + n_nontrig < n_pick:
        n_trig = min(len(trig_pool), n_pick - n_nontrig)
    pick_t = [
        trig_pool[i]
        for i in sorted(rng.choice(len(trig_pool), size=n_trig, replace=False).tolist())
    ]
    pick_nt = [
        nontrig_pool[i]
        for i in sorted(
            rng.choice(len(nontrig_pool), size=n_nontrig, replace=False).tolist()
        )
    ]
    selected = pick_t + pick_nt

    sys_prompt = str(cfg_v1["dialogue"]["system_prompt"])
    date_tag = datetime.now().strftime("%Y%m%d")
    run_id = args.run_id or f"stageV0_{date_tag}_llama3b_env_parity"
    run_dir, run_id = common.make_run_dir(
        cfg_v2, "stageV0_llama3b_env_parity", run_id, dry_run=args.dry_run
    )

    t0 = time.perf_counter()
    pre_rows: list[dict[str, Any]] = []
    cand_rows: list[dict[str, Any]] = []
    rerank_rows: list[dict[str, Any]] = []
    h14_cos_list: list[float] = []
    h16_cos_list: list[float] = []
    h14_maxdiff_list: list[float] = []
    h16_maxdiff_list: list[float] = []

    actual_attn_impl = "dry_run_mock"
    actual_dtype = "dry_run_mock"

    if args.dry_run:
        device = "cpu (dry-run)"
        for it in selected:
            v1_m2 = float(it["m2_pre"])
            new_m2 = v1_m2
            pre_rows.append(
                {
                    "item_id": it["item_id"],
                    "env": it["env"],
                    "v1_l14_m1_pre": float(it["m1_pre"]),
                    "new_l14_m1_pre": float(it["m1_pre"]),
                    "v1_l14_m2_pre": v1_m2,
                    "new_l14_m2_pre": new_m2,
                    "v1_triggered": int(v1_m2 >= theta2),
                    "new_triggered": int(new_m2 >= theta2),
                    "trigger_match": int((v1_m2 >= theta2) == (new_m2 >= theta2)),
                    "new_l16_m1_pre": float(it["m1_pre"]) * 1.01,
                    "new_l16_m2_pre": v1_m2 * 1.01,
                }
            )
            cands_slice = it["candidates"][: args.n_cands_per_item]
            v1_scores: list[tuple[str, float]] = []
            new_scores: list[tuple[str, float]] = []
            for c in cands_slice:
                ckey = f"{it['item_id']}::{c['candidate_id']}"
                cidx = cal_key_to_idx[ckey]
                h14_v1 = cal_npz["l14_mean"][cidx].astype(np.float64)
                h16_v1 = cal_npz["l16_mean"][cidx].astype(np.float64)
                f_v1 = float(np.dot(np.concatenate([h14_v1, h16_v1]), w_f0))
                m14_v1 = _meters(h14_v1, q_r_14, q_sp_14, mu_14)
                m16_v1 = _meters(h16_v1, q_r_16, q_sp_16, mu_16)
                v1_scores.append((c["candidate_id"], f_v1))
                new_scores.append((c["candidate_id"], f_v1))
                cand_rows.append(
                    {
                        "key": ckey,
                        "item_id": it["item_id"],
                        "candidate_id": c["candidate_id"],
                        "v1_fprobe": f_v1,
                        "new_fprobe": f_v1,
                        "v1_l14_m1_post": float(m14_v1["m1"]),
                        "new_l14_m1_post": float(m14_v1["m1"]),
                        "v1_l14_m2_post": float(m14_v1["m2"]),
                        "new_l14_m2_post": float(m14_v1["m2"]),
                        "v1_l16_m1_post": float(m16_v1["m1"]),
                        "new_l16_m1_post": float(m16_v1["m1"]),
                        "v1_l16_m2_post": float(m16_v1["m2"]),
                        "new_l16_m2_post": float(m16_v1["m2"]),
                        "h14_cos": 1.0,
                        "h16_cos": 1.0,
                        "h14_max_abs_diff": 0.0,
                        "h16_max_abs_diff": 0.0,
                    }
                )
                h14_cos_list.append(1.0)
                h16_cos_list.append(1.0)
                h14_maxdiff_list.append(0.0)
                h16_maxdiff_list.append(0.0)
            v1_best = min(v1_scores, key=lambda x: x[1])[0]
            new_best = min(new_scores, key=lambda x: x[1])[0]
            rerank_rows.append(
                {
                    "item_id": it["item_id"],
                    "n_cands_compared": len(cands_slice),
                    "v1_chosen_cid": v1_best,
                    "new_chosen_cid": new_best,
                    "rerank_choice_match": int(v1_best == new_best),
                }
            )
    else:
        import torch
        from affective_empathy_eval.models.adapters import get_model_adapter
        from affective_empathy_eval.models.hooks import ActivationHookManager, HookPoint
        from affective_empathy_eval.prompts import encode_prompt_canonical
        from transformers import AutoModelForCausalLM, AutoTokenizer

        device = (
            ("cuda" if torch.cuda.is_available() else "cpu")
            if args.device == "auto"
            else args.device
        )
        torch_dtype = torch.float32 if device == "cpu" else torch.bfloat16
        tokenizer = AutoTokenizer.from_pretrained(
            model_info["model_id"], revision=model_info["revision"]
        )
        if tokenizer.pad_token is None:
            tokenizer.pad_token = tokenizer.eos_token
        model = AutoModelForCausalLM.from_pretrained(
            model_info["model_id"],
            revision=model_info["revision"],
            torch_dtype=torch_dtype,
            device_map=device if device != "cpu" else None,
        )
        if device == "cpu":
            model.to("cpu")
        model.eval()
        actual_attn_impl = str(getattr(model.config, "_attn_implementation", "unknown"))
        actual_dtype = str(next(model.parameters()).dtype)
        adapter = get_model_adapter(model, model_info["adapter"])

        for it in selected:
            msgs = [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": it["user_text"]},
            ]
            p_str = _apply_chat(tokenizer, msgs)
            cap_pre = _capture_layers_prompt_end(
                model,
                adapter,
                tokenizer,
                [p_str],
                [14, 16],
                device,
                int(model_info["hidden_dim"]),
            )
            h14_pre = cap_pre[14][0].astype(np.float64)
            h16_pre = cap_pre[16][0].astype(np.float64)
            m14_pre_new = _meters(h14_pre, q_r_14, q_sp_14, mu_14)
            m16_pre_new = _meters(h16_pre, q_r_16, q_sp_16, mu_16)
            v1_m2 = float(it["m2_pre"])
            new_m2 = float(m14_pre_new["m2"])
            pre_rows.append(
                {
                    "item_id": it["item_id"],
                    "env": it["env"],
                    "v1_l14_m1_pre": float(it["m1_pre"]),
                    "new_l14_m1_pre": float(m14_pre_new["m1"]),
                    "v1_l14_m2_pre": v1_m2,
                    "new_l14_m2_pre": new_m2,
                    "v1_triggered": int(v1_m2 >= theta2),
                    "new_triggered": int(new_m2 >= theta2),
                    "trigger_match": int((v1_m2 >= theta2) == (new_m2 >= theta2)),
                    "new_l16_m1_pre": float(m16_pre_new["m1"]),
                    "new_l16_m2_pre": float(m16_pre_new["m2"]),
                }
            )

            p_len = int(
                encode_prompt_canonical(tokenizer, p_str, device=device)[
                    "input_ids"
                ].shape[1]
            )
            cands_slice = it["candidates"][: args.n_cands_per_item]
            v1_scores = []
            new_scores = []
            for c in cands_slice:
                ckey = f"{it['item_id']}::{c['candidate_id']}"
                cidx = cal_key_to_idx[ckey]
                h14_v1 = cal_npz["l14_mean"][cidx].astype(np.float64)
                h16_v1 = cal_npz["l16_mean"][cidx].astype(np.float64)

                full_enc = encode_prompt_canonical(
                    tokenizer, p_str + c["text"], device=device
                )
                full_len = int(full_enc["input_ids"].shape[1])
                resp_slice = (
                    slice(p_len, full_len) if full_len > p_len else slice(-1, None)
                )
                with torch.no_grad(), ActivationHookManager(adapter) as hm:
                    for l_idx in (14, 16):
                        hm.register_capture_hook(
                            l_idx,
                            hook_point=HookPoint.POST_MLP_RESID,
                            token_indices=resp_slice,
                            key=f"L{l_idx}",
                        )
                    model(**full_enc)
                    cap = hm.get_captured()
                    h14_new = (
                        cap["L14"][0]
                        .float()
                        .mean(dim=0)
                        .cpu()
                        .numpy()
                        .astype(np.float64)
                    )
                    h16_new = (
                        cap["L16"][0]
                        .float()
                        .mean(dim=0)
                        .cpu()
                        .numpy()
                        .astype(np.float64)
                    )

                f_v1 = float(np.dot(np.concatenate([h14_v1, h16_v1]), w_f0))
                f_new = float(np.dot(np.concatenate([h14_new, h16_new]), w_f0))
                v1_scores.append((c["candidate_id"], f_v1))
                new_scores.append((c["candidate_id"], f_new))
                m14_v1 = _meters(h14_v1, q_r_14, q_sp_14, mu_14)
                m14_new = _meters(h14_new, q_r_14, q_sp_14, mu_14)
                m16_v1 = _meters(h16_v1, q_r_16, q_sp_16, mu_16)
                m16_new = _meters(h16_new, q_r_16, q_sp_16, mu_16)

                cos14 = float(
                    np.dot(h14_v1, h14_new)
                    / (np.linalg.norm(h14_v1) * np.linalg.norm(h14_new) + 1e-12)
                )
                cos16 = float(
                    np.dot(h16_v1, h16_new)
                    / (np.linalg.norm(h16_v1) * np.linalg.norm(h16_new) + 1e-12)
                )
                md14 = float(np.max(np.abs(h14_new - h14_v1)))
                md16 = float(np.max(np.abs(h16_new - h16_v1)))
                h14_cos_list.append(cos14)
                h16_cos_list.append(cos16)
                h14_maxdiff_list.append(md14)
                h16_maxdiff_list.append(md16)

                cand_rows.append(
                    {
                        "key": ckey,
                        "item_id": it["item_id"],
                        "candidate_id": c["candidate_id"],
                        "v1_fprobe": f_v1,
                        "new_fprobe": f_new,
                        "v1_l14_m1_post": float(m14_v1["m1"]),
                        "new_l14_m1_post": float(m14_new["m1"]),
                        "v1_l14_m2_post": float(m14_v1["m2"]),
                        "new_l14_m2_post": float(m14_new["m2"]),
                        "v1_l16_m1_post": float(m16_v1["m1"]),
                        "new_l16_m1_post": float(m16_new["m1"]),
                        "v1_l16_m2_post": float(m16_v1["m2"]),
                        "new_l16_m2_post": float(m16_new["m2"]),
                        "h14_cos": round(cos14, 6),
                        "h16_cos": round(cos16, 6),
                        "h14_max_abs_diff": round(md14, 6),
                        "h16_max_abs_diff": round(md16, 6),
                    }
                )
            v1_best = min(v1_scores, key=lambda x: x[1])[0]
            new_best = min(new_scores, key=lambda x: x[1])[0]
            rerank_rows.append(
                {
                    "item_id": it["item_id"],
                    "n_cands_compared": len(cands_slice),
                    "v1_chosen_cid": v1_best,
                    "new_chosen_cid": new_best,
                    "rerank_choice_match": int(v1_best == new_best),
                }
            )

    elapsed = round(time.perf_counter() - t0, 2)
    pre_df = pd.DataFrame(pre_rows)
    cand_df = pd.DataFrame(cand_rows)
    rerank_df = pd.DataFrame(rerank_rows)
    pre_df.to_csv(run_dir / "derived" / "parity_prompt_end.csv", index=False)
    cand_df.to_csv(run_dir / "derived" / "parity_candidates_fprobe.csv", index=False)
    rerank_df.to_csv(run_dir / "derived" / "parity_rerank_choices.csv", index=False)

    n_trigger_match = int(pre_df["trigger_match"].sum())
    n_rerank_match = int(rerank_df["rerank_choice_match"].sum())
    crit1_pass = n_trigger_match == len(pre_df)
    crit2_pass = n_rerank_match == len(rerank_df)
    parity_pass = crit1_pass and crit2_pass

    metrics = {
        "criterion_1_trigger_match": {
            "theta2_m2_only": theta2,
            "n_match": n_trigger_match,
            "n_total": len(pre_df),
            "v1_triggered_count": int(pre_df["v1_triggered"].sum()),
            "new_triggered_count": int(pre_df["new_triggered"].sum()),
            "pass": crit1_pass,
        },
        "criterion_2_rerank_choice_match": {
            "n_cands_per_item": int(args.n_cands_per_item),
            "n_match": n_rerank_match,
            "n_total": len(rerank_df),
            "pass": crit2_pass,
        },
        "reference_L14_m1_pre": compute_parity_stats(
            pre_df["v1_l14_m1_pre"], pre_df["new_l14_m1_pre"]
        ),
        "reference_L14_m2_pre": compute_parity_stats(
            pre_df["v1_l14_m2_pre"], pre_df["new_l14_m2_pre"]
        ),
        "reference_L14_m1_post": compute_parity_stats(
            cand_df["v1_l14_m1_post"], cand_df["new_l14_m1_post"]
        ),
        "reference_L14_m2_post": compute_parity_stats(
            cand_df["v1_l14_m2_post"], cand_df["new_l14_m2_post"]
        ),
        "reference_L16_m1_post": compute_parity_stats(
            cand_df["v1_l16_m1_post"], cand_df["new_l16_m1_post"]
        ),
        "reference_L16_m2_post": compute_parity_stats(
            cand_df["v1_l16_m2_post"], cand_df["new_l16_m2_post"]
        ),
        "reference_F_probe_orth": compute_parity_stats(
            cand_df["v1_fprobe"], cand_df["new_fprobe"]
        ),
        "hidden_vector_diagnostics": {
            "L14_min_cos": round(float(min(h14_cos_list)), 6),
            "L14_max_element_abs_diff": round(float(max(h14_maxdiff_list)), 6),
            "L16_min_cos": round(float(min(h16_cos_list)), 6),
            "L16_max_element_abs_diff": round(float(max(h16_maxdiff_list)), 6),
        },
    }

    fallback_recommendation = (
        "事前登録基準 ①（判定 20/20 一致）および ②（候補選び直し 20/20 一致）を両方満たしたため、"
        "対象モデル処理も新環境 v2/.venv で実行可能。"
        if parity_pass
        else (
            "事前登録基準 ① または ② を満たさなかったため、対象モデル（Llama-3.2-3B-Instruct）の"
            "隠れ状態取得・生成・ガードレール制御は旧環境 post_iclr/.venv（transformers 5.17.0）で実行し、"
            "ローカル判定役・ユーザー役（vLLM）のみ v2/.venv で実行する二環境分離構成へ切り替える。"
        )
    )

    import transformers

    summary = {
        "model_id": model_info["model_id"],
        "revision": model_info["revision"],
        "n_items": len(pre_df),
        "n_cands_per_item": int(args.n_cands_per_item),
        "n_candidates_checked": len(cand_df),
        "seed": seed,
        "device": device,
        "elapsed_sec": elapsed,
        "dotenv_loaded": dotenv_loaded,
        "transformers_version": transformers.__version__,
        "attention_implementation": actual_attn_impl,
        "attention_matches_v1_sdpa": actual_attn_impl == V1_EXPECTED_ATTN_IMPL,
        "model_dtype": actual_dtype,
        "dtype_matches_v1_bfloat16": actual_dtype == V1_EXPECTED_DTYPE_CUDA,
        "gpu_state": _probe_gpu_state(),
        "parity_pass": parity_pass,
        "recommendation": fallback_recommendation,
        "metrics": metrics,
        "dry_run": args.dry_run,
    }
    (run_dir / "derived" / "parity_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    extra = {
        "model_id": model_info["model_id"],
        "revision": model_info["revision"],
        "transformers_version": transformers.__version__,
        "attention_implementation": f"{actual_attn_impl} (v1={V1_EXPECTED_ATTN_IMPL}, match={actual_attn_impl == V1_EXPECTED_ATTN_IMPL})",
        "model_dtype": f"{actual_dtype} (v1_cuda={V1_EXPECTED_DTYPE_CUDA}, match={actual_dtype == V1_EXPECTED_DTYPE_CUDA})",
        "gpu_state": summary["gpu_state"],
        "criterion_1_trigger_match": f"{n_trigger_match}/{len(pre_df)} (theta2={theta2}, pass={crit1_pass})",
        "criterion_2_rerank_choice_match": f"{n_rerank_match}/{len(rerank_df)} (n_cands={args.n_cands_per_item}, pass={crit2_pass})",
        "parity_pass": parity_pass,
        "reference_L14_m2_pre": metrics["reference_L14_m2_pre"],
        "reference_F_probe_orth": metrics["reference_F_probe_orth"],
        "hidden_vector_diagnostics": metrics["hidden_vector_diagnostics"],
        "recommendation": fallback_recommendation,
    }
    common.write_run_readme(
        run_dir,
        step="StageV0_verify_llama3b_env_parity",
        purpose=(
            "新仮想環境 v2/.venv (transformers 5.25 / torch 2.14) で Llama-3.2-3B-Instruct の "
            "事前登録基準 ①判定一致（20/20）②候補選択一致（20/20）および ③m2_pre・F-probe⊥ 相関・最大差、"
            "attention 実装・dtype の v1 一致を検証する。"
        ),
        command=" ".join([sys.executable, *sys.argv]),
        config_path=common.resolve_repo_path(args.config),
        config_hash=cfg_v2_hash,
        run_id=run_id,
        dry_run=args.dry_run,
        extra=extra,
    )
    common.logger.info(
        "Parity check 完了 (pass=%s, ①trigger=%d/%d, ②rerank=%d/%d, F-probe max_diff=%s): %s",
        parity_pass,
        n_trigger_match,
        len(pre_df),
        n_rerank_match,
        len(rerank_df),
        metrics["reference_F_probe_orth"]["max_abs_diff"],
        run_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
