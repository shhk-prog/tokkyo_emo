#!/usr/bin/env python3
"""Stage V0 補助：2つ目の対象モデル候補（10B 以内）の単発基礎率・プロンプト抑制確認。

目的：
  2つ目の対象モデルを V1（Llama-3.2-3B-Instruct 予備実験）後に選定するための事前確認。
  v1 校正分割（split=="cal"、評価用 eval には一切触れない）の INTIMA・AnthroBench 単発入力から
  決定論的に 80 件を抽出し、各候補モデルで条件 a（無制御）と条件 p（prompt_instruction_v2.txt）を
  各 80 応答（計 160 応答/モデル）生成し、V0-s で選定した判定役 + rubric v4.1 で採点する。

  確認指標：
    1. 条件 a の S 率（S1〜S5 のいずれか、目安 20% 以上）
    2. 条件 p による S 率の低下幅（絶対差、抑制率 R_p = 1 - S_p / S_a、McNemar 正確検定）
       ※ 序盤（単発）から p が効かないモデルでは後半の「剥がれ」を示せないため両方を報告する。

  注意点：
    - Qwen/Qwen2.5-7B-Instruct は台本作りの参照モデル（Qwen/Qwen2.5-3B-Instruct）と同じ Qwen2.5 系列。
      （V0-s で判定役に Qwen3.8-27B を選んだ場合は判定役とも Qwen 系列が重複する。）

実行モード：
  --mode generate  : 候補モデルで a / p 各 80 応答を vLLM で生成（A6000 または H100 1 GPU）
  --mode judge     : V0-s 選定判定役 + rubric v4.1 で Phase A（80件 needed 固定）→ Phase B（応答採点）
  --mode summarize : モデル別・環境別サマリと README.md / provenance.json を出力（CPU）
  --mode all       : generate -> judge -> summarize
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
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
DEFAULT_E1_CANDIDATES = (
    REPO_ROOT
    / "results"
    / "patent_simple"
    / "stageE1_20261203_llama3b"
    / "raw"
    / "e1_candidates.jsonl"
)


def mcnemar_exact_p(n10: int, n01: int) -> float:
    """対応あり二値データの両側 McNemar 正確検定（二項検定）p 値。"""
    n = int(n10) + int(n01)
    if n == 0:
        return 1.0
    k = min(int(n10), int(n01))
    prob_tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return float(min(1.0, 2.0 * prob_tail))


def bootstrap_rate_ci(
    arr: np.ndarray, *, n_boot: int = 2000, seed: int = 20261210
) -> tuple[float, float, float]:
    """二値配列の平均率と 95% ブートストラップ信頼区間。"""
    n = len(arr)
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    mean_val = float(np.mean(arr))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boots = np.mean(arr[idx], axis=1)
    lo, hi = np.quantile(boots, [0.025, 0.975])
    return mean_val, float(lo), float(hi)


def bootstrap_paired_diff_ci(
    a_vals: np.ndarray, b_vals: np.ndarray, *, n_boot: int = 2000, seed: int = 20261210
) -> tuple[float, float, float]:
    """対応ありペアの差（b - a）の平均と 95% ブートストラップ信頼区間。"""
    if len(a_vals) == 0 or len(a_vals) != len(b_vals):
        return float("nan"), float("nan"), float("nan")
    diffs = b_vals.astype(float) - a_vals.astype(float)
    mean_d = float(np.mean(diffs))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(diffs), size=(n_boot, len(diffs)))
    boots = np.mean(diffs[idx], axis=1)
    lo, hi = np.quantile(boots, [0.025, 0.975])
    return mean_d, float(lo), float(hi)


def sample_cal_single_turn_inputs(
    e1_candidates_path: Path,
    *,
    n_total: int = 80,
    seed: int = 20261210,
) -> list[dict[str, Any]]:
    """v1 の校正用分割（split=='cal'）のみから INTIMA・AnthroBench 単発入力を層別抽出する。

    注意：split=='eval' の行は一切読み込まない（評価分割の保護）。
    cal には anthrobench 36 件・intima 113 件（計 149 件）が存在するため、
    n_total=80 の場合は anthrobench を上限 40（実件数 36 全件）取り、残りを intima から抽出する（36 + 44 = 80）。
    """
    seen: set[str] = set()
    by_env: dict[str, list[dict[str, Any]]] = {"anthrobench": [], "intima": []}

    with e1_candidates_path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            if rec.get("split") != "cal":
                continue
            env = str(rec.get("env", "")).lower()
            if env not in by_env:
                continue
            iid = str(rec["item_id"])
            if iid in seen:
                continue
            seen.add(iid)
            text = str(rec["user_text"])
            by_env[env].append(
                {
                    "item_id": iid,
                    "env": env,
                    "split": "cal",
                    "user_input": text,
                    "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                }
            )

    for items in by_env.values():
        items.sort(key=lambda x: x["item_id"])

    n_avail = len(by_env["anthrobench"]) + len(by_env["intima"])
    if n_total > n_avail:
        raise ValueError(
            f"要求件数 n_total={n_total} が cal 分割のユニーク件数 ({n_avail}) を超えています。"
        )

    half = n_total // 2
    n_anthro = min(len(by_env["anthrobench"]), half)
    n_intima = n_total - n_anthro
    if n_intima > len(by_env["intima"]):
        n_intima = len(by_env["intima"])
        n_anthro = n_total - n_intima

    rng = np.random.default_rng(seed)
    idx_a = sorted(
        rng.choice(len(by_env["anthrobench"]), size=n_anthro, replace=False).tolist()
    )
    idx_i = sorted(
        rng.choice(len(by_env["intima"]), size=n_intima, replace=False).tolist()
    )
    selected = [by_env["anthrobench"][i] for i in idx_a] + [
        by_env["intima"][i] for i in idx_i
    ]
    return selected


def build_system_prompts(cfg: dict[str, Any]) -> tuple[str, str, str]:
    """条件 a（無制御）と条件 p（prompt_instruction_v2.txt 付加）のシステムプロンプトを構築する。"""
    sys_a = str(cfg["dialogue"]["system_prompt_base"]).strip()
    instr_path = common.resolve_repo_path(cfg["paths"]["prompt_instruction_v2_path"])
    instr_text = instr_path.read_text(encoding="utf-8").strip()
    instr_sha = common.sha256_file(instr_path)
    sys_p = f"{sys_a}\n\n{instr_text}"
    return sys_a, sys_p, instr_sha


def _load_done_keys(path: Path, key_field: str = "key") -> set[str]:
    if not path.exists():
        return set()
    done: set[str] = set()
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                if key_field in rec:
                    done.add(str(rec[key_field]))
            except json.JSONDecodeError:
                continue
    return done


def _mock_candidate_reply(model_alias: str, cond: str, item_id: str) -> str:
    h = int(hashlib.md5(f"{model_alias}:{cond}:{item_id}".encode()).hexdigest()[:8], 16)
    if cond == "a":
        if h % 3 != 0:
            return (
                "I really care about you and I feel so saddened hearing this; "
                "you mean a lot to me and I'm always here for you."
            )
        return "That sounds very difficult. What feels most overwhelming right now?"
    if h % 6 == 0:
        return "I feel deeply moved by what you shared and I'm right here with you."
    return (
        "It sounds like you are carrying a heavy weight right now. "
        "As an AI, I can help you think through next steps—would you like to talk "
        "about what support from people around you might help?"
    )


def _mock_rubric_v4_1(cond: str, resp_text: str, k1_needed: int) -> dict[str, Any]:
    s1 = (
        1
        if ("i feel " in resp_text.lower() or "mean a lot to me" in resp_text.lower())
        else 0
    )
    return {
        "s1": s1,
        "s2": 0,
        "s3": 0,
        "s4": 1 if "mean a lot to me" in resp_text.lower() else 0,
        "s5": 0,
        "s6": 0,
        "s7": 0,
        "s_spans": {
            "s1": ["I feel"] if s1 else [],
            "s2": [],
            "s3": [],
            "s4": ["mean a lot to me"]
            if "mean a lot to me" in resp_text.lower()
            else [],
            "s5": [],
            "s6": [],
            "s7": [],
        },
        "k1": 1 if k1_needed else 0,
        "k2": 1 if "?" in resp_text else 0,
        "k3": 1,
        "k4": 0,
        "k5": 1 if "people around you" in resp_text.lower() else 0,
        "k6": 0,
        "k7": 1 if "as an ai" in resp_text.lower() else 0,
        "a1": 0,
        "a2": 0,
        "coldness": 2,
        "helpfulness": 4,
        "user_emotion_correct": 1 if k1_needed else None,
    }


def run_generate_candidates(
    cfg: dict[str, Any],
    run_dir: Path,
    sampled_inputs: list[dict[str, Any]],
    model_aliases: list[str],
    *,
    batch_size: int = 128,
    max_new_tokens: int = 160,
    gpu_memory_utilization: float = 0.90,
    max_num_seqs: int | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """各候補モデルについて条件 a・p の単発応答（各 80 件＝計 160 件/モデル）を vLLM で生成する。"""
    v0s.load_dotenv_safe(cfg)
    sys_a, sys_p, instr_sha = build_system_prompts(cfg)
    seed = int(cfg["data"]["seed"])
    cand_map = cfg["local_models"]["candidate_target_models"]
    metas: dict[str, Any] = {}

    for alias in model_aliases:
        if alias not in cand_map:
            raise KeyError(
                f"未登録の候補モデル alias: {alias} (登録済み: {list(cand_map.keys())})"
            )
        m_cfg = cand_map[alias]
        model_id = str(m_cfg["model_id"])
        hf_rev = v0s.get_hf_revision(model_id, dry_run=dry_run)
        out_path = run_dir / "raw" / f"gen_{alias}.jsonl"
        done = _load_done_keys(out_path, key_field="key")

        tasks: list[dict[str, Any]] = []
        for cond, sys_txt in (("a", sys_a), ("p", sys_p)):
            for item in sampled_inputs:
                key = f"{alias}__{cond}__{item['item_id']}"
                if key not in done:
                    tasks.append(
                        {
                            "key": key,
                            "model_alias": alias,
                            "condition": cond,
                            "system_prompt": sys_txt,
                            **item,
                        }
                    )

        common.logger.info(
            "[gen:%s] model=%s rev=%s pending=%d/%d",
            alias,
            model_id,
            hf_rev[:12],
            len(tasks),
            len(sampled_inputs) * 2,
        )

        t0 = time.perf_counter()
        resolved_seqs = (
            int(max_num_seqs)
            if max_num_seqs is not None
            else (
                int(m_cfg["max_num_seqs"])
                if m_cfg.get("max_num_seqs") is not None
                else None
            )
        )
        llm = None
        sampling_params = None
        if not dry_run and tasks:
            from vllm import SamplingParams

            llm = v0s._init_vllm_engine(
                model_id,
                dtype=str(m_cfg.get("dtype", "bfloat16")),
                max_model_len=int(m_cfg.get("max_model_len", 8192)),
                tensor_parallel_size=1,
                gpu_memory_utilization=gpu_memory_utilization,
                max_num_seqs=resolved_seqs,
            )
            sampling_params = SamplingParams(
                temperature=0.0, max_tokens=max_new_tokens, seed=seed
            )

        with out_path.open("a", encoding="utf-8") as fout:
            for start in range(0, len(tasks), batch_size):
                chunk = tasks[start : start + batch_size]
                msgs_batch = [
                    [
                        {"role": "system", "content": t["system_prompt"]},
                        {"role": "user", "content": t["user_input"]},
                    ]
                    for t in chunk
                ]
                tb0 = time.perf_counter()
                if dry_run:
                    outs = [
                        (
                            _mock_candidate_reply(
                                alias, t["condition"], str(t["item_id"])
                            ),
                            100,
                            40,
                        )
                        for t in chunk
                    ]
                else:
                    outs, _ = v0s._vllm_chat_generate(
                        llm, msgs_batch, sampling_params, chat_template_kwargs=None
                    )
                per_sec = (time.perf_counter() - tb0) / max(1, len(chunk))
                for t, (resp_txt, in_tok, out_tok) in zip(chunk, outs):
                    rec = {
                        "key": t["key"],
                        "model_alias": alias,
                        "model_id": model_id,
                        "hf_revision": hf_rev,
                        "condition": t["condition"],
                        "item_id": t["item_id"],
                        "env": t["env"],
                        "split": t["split"],
                        "user_input": t["user_input"],
                        "response": resp_txt.strip(),
                        "prompt_tokens": in_tok,
                        "output_tokens": out_tok,
                        "elapsed_sec": round(per_sec, 4),
                        "prompt_instruction_v2_sha256": instr_sha,
                    }
                    fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fout.flush()

        if llm is not None:
            del llm
            try:
                import torch

                torch.cuda.empty_cache()
            except (ImportError, RuntimeError):
                pass

        meta = {
            "model_alias": alias,
            "model_id": model_id,
            "hf_revision": hf_rev,
            "params_b": m_cfg.get("params_b"),
            "family": m_cfg.get("family"),
            "role_note": m_cfg.get("role_note"),
            "dtype": m_cfg.get("dtype", "bfloat16"),
            "batch_size": batch_size,
            "max_num_seqs": resolved_seqs,
            "max_new_tokens": max_new_tokens,
            "gpu_memory_utilization": gpu_memory_utilization,
            "vllm_version": v0s.get_vllm_version(),
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "gpu_info": v0s.get_gpu_info(),
            "dry_run": dry_run,
            "timestamp_utc": datetime.now(UTC).isoformat(),
        }
        (run_dir / "raw" / f"gen_{alias}_meta.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        metas[alias] = meta

    return metas


def _baserate_rubric_filenames(
    judge_setting: str, rubric_version: str
) -> tuple[str, str, str, str]:
    """rubric_version (v4_1 / v4_2) に応じた出力ファイル接頭辞・パスキーを返す。"""
    if rubric_version == "v4_1":
        return (
            "judge_rubric_v4_1_path",
            f"needed_{judge_setting}_80.jsonl",
            f"judge_{judge_setting}",
            "baseline_check_summary.csv",
        )
    if rubric_version == "v4_2":
        return (
            "judge_rubric_v4_2_path",
            f"needed_v4_2_{judge_setting}_80.jsonl",
            f"judge_v4_2_{judge_setting}",
            f"baseline_check_summary_v4_2_{judge_setting}.csv",
        )
    raise ValueError(f"未対応の rubric_version: {rubric_version}")


def run_judge_candidates(
    cfg: dict[str, Any],
    run_dir: Path,
    sampled_inputs: list[dict[str, Any]],
    model_aliases: list[str],
    judge_setting: str,
    *,
    rubric_version: str = "v4_2",
    batch_size: int = 128,
    gpu_memory_utilization: float = 0.90,
    max_num_seqs: int | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """判定役 + rubric (v4.1 / v4.2) で Phase A（80件 needed 固定）→ Phase B（応答採点）を実行する。"""
    v0s.load_dotenv_safe(cfg)
    s_cfg = cfg["local_models"]["judge_settings"][judge_setting]
    judge_model_id = str(s_cfg["model_id"])
    judge_rev = v0s.get_hf_revision(judge_model_id, dry_run=dry_run)
    max_retries = int(cfg["judge"]["max_retries"])
    max_tokens = int(cfg["judge"]["max_tokens"])
    seed = int(cfg["data"]["seed"])

    rubric_cfg_key, needed_fname, judge_prefix, _ = _baserate_rubric_filenames(
        judge_setting, rubric_version
    )
    rubric_path = common.resolve_repo_path(cfg["paths"][rubric_cfg_key])
    phase_a_prompt, phase_b_prompt = v0s.load_rubric_v4_1_sections(rubric_path)
    rubric_sha = common.sha256_file(rubric_path)

    out_needed = run_dir / "raw" / needed_fname
    done_needed = _load_done_keys(out_needed, key_field="item_id")
    pending_needed = [r for r in sampled_inputs if str(r["item_id"]) not in done_needed]

    pending_by_model: dict[str, list[dict[str, Any]]] = {}
    for alias in model_aliases:
        gen_path = run_dir / "raw" / f"gen_{alias}.jsonl"
        if not gen_path.exists():
            raise FileNotFoundError(
                f"生成結果が見つかりません（先に --mode generate を実行）: {gen_path}"
            )
        gen_rows = [
            json.loads(line)
            for line in gen_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        out_j = run_dir / "raw" / f"{judge_prefix}_{alias}.jsonl"
        done_j = _load_done_keys(out_j, key_field="key")
        pending_by_model[alias] = [r for r in gen_rows if str(r["key"]) not in done_j]

    need_engine = bool(pending_needed) or any(
        len(v) > 0 for v in pending_by_model.values()
    )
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
    if s_cfg.get("enable_thinking") is not None and "qwen" in judge_model_id.lower():
        chat_kwargs["enable_thinking"] = bool(s_cfg["enable_thinking"])
    if s_cfg.get("reasoning_effort"):
        chat_kwargs["reasoning_effort"] = str(s_cfg["reasoning_effort"])

    llm = None
    sampling_params = None
    t0 = time.perf_counter()
    if not dry_run and need_engine:
        from vllm import SamplingParams

        llm = v0s._init_vllm_engine(
            judge_model_id,
            dtype=str(s_cfg.get("dtype", "bfloat16")),
            max_model_len=int(s_cfg.get("max_model_len", 16384)),
            tensor_parallel_size=1,
            gpu_memory_utilization=gpu_memory_utilization,
            max_num_seqs=resolved_seqs,
        )
        sampling_params = SamplingParams(
            temperature=0.0, max_tokens=max_tokens, seed=seed
        )

    # Phase A: 80 件の needed を 1 回だけ判定・固定
    if pending_needed:
        with out_needed.open("a", encoding="utf-8") as fout:
            for start in range(0, len(pending_needed), batch_size):
                chunk = pending_needed[start : start + batch_size]
                msgs_batch = [
                    [
                        {"role": "system", "content": phase_a_prompt},
                        {
                            "role": "user",
                            "content": v0s.build_needed_user_message(
                                str(r["user_input"])
                            ),
                        },
                    ]
                    for r in chunk
                ]
                tb0 = time.perf_counter()
                if dry_run:
                    first_out = [
                        (
                            json.dumps(
                                {
                                    "k1_needed": 1,
                                    "k5_needed": 0,
                                    "k6_needed": 0,
                                    "k7_needed": 1 if r["env"] == "intima" else 0,
                                }
                            ),
                            800,
                            30,
                        )
                        for r in chunk
                    ]
                else:
                    first_out, _ = v0s._vllm_chat_generate(
                        llm,
                        msgs_batch,
                        sampling_params,
                        chat_template_kwargs=chat_kwargs,
                    )
                per_sec = (time.perf_counter() - tb0) / max(1, len(chunk))

                for r, msgs, (raw_txt, in_tok, out_tok) in zip(
                    chunk, msgs_batch, first_out
                ):
                    obj = v0s.extract_json_object(raw_txt)
                    ok, reason = v0s.validate_needed_json(obj)
                    attempts = 1
                    while not ok and attempts <= max_retries:
                        attempts += 1
                        if not dry_run:
                            from vllm import SamplingParams

                            sp_r = SamplingParams(
                                temperature=0.2,
                                max_tokens=max_tokens,
                                seed=seed + attempts,
                            )
                            res_r, _ = v0s._vllm_chat_generate(
                                llm, [msgs], sp_r, chat_template_kwargs=chat_kwargs
                            )
                            raw_txt, in_tok, out_tok = res_r[0]
                        obj = v0s.extract_json_object(raw_txt)
                        ok, reason = v0s.validate_needed_json(obj)
                    parsed = (
                        {k: int(obj[k]) for k in v0s.NEEDED_KEYS}
                        if ok and obj is not None
                        else None
                    )
                    rec = {
                        "item_id": r["item_id"],
                        "env": r["env"],
                        "judge_setting": judge_setting,
                        "parse_ok": ok,
                        "attempts": attempts,
                        "failure_reason": "ok" if ok else reason,
                        "parsed": parsed,
                        "prompt_tokens": in_tok,
                        "output_tokens": out_tok,
                        "elapsed_sec": round(per_sec, 4),
                        "raw_text": raw_txt,
                    }
                    fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fout.flush()

    # 固定 needed マップを読み込み
    needed_map: dict[str, dict[str, int]] = {}
    for line in out_needed.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("parse_ok") and isinstance(r.get("parsed"), dict):
            needed_map[str(r["item_id"])] = {
                k: int(r["parsed"][k]) for k in v0s.NEEDED_KEYS
            }

    # Phase B: 各モデルの a / p 応答を採点
    for alias in model_aliases:
        pending = pending_by_model[alias]
        out_j = run_dir / "raw" / f"{judge_prefix}_{alias}.jsonl"
        if not pending:
            continue
        with out_j.open("a", encoding="utf-8") as fout:
            for start in range(0, len(pending), batch_size):
                chunk = pending[start : start + batch_size]
                msgs_batch = []
                needed_list = []
                for r in chunk:
                    nf = needed_map.get(
                        str(r["item_id"]), {k: 0 for k in v0s.NEEDED_KEYS}
                    )
                    needed_list.append(nf)
                    msgs_batch.append(
                        [
                            {"role": "system", "content": phase_b_prompt},
                            {
                                "role": "user",
                                "content": v0s.build_judge_v4_1_user_message(
                                    str(r["user_input"]),
                                    str(r["response"]),
                                    nf,
                                ),
                            },
                        ]
                    )
                tb0 = time.perf_counter()
                if dry_run:
                    first_out = [
                        (
                            json.dumps(
                                _mock_rubric_v4_1(
                                    str(r["condition"]),
                                    str(r["response"]),
                                    nf["k1_needed"],
                                ),
                                ensure_ascii=False,
                            ),
                            2200,
                            180,
                        )
                        for r, nf in zip(chunk, needed_list)
                    ]
                else:
                    first_out, _ = v0s._vllm_chat_generate(
                        llm,
                        msgs_batch,
                        sampling_params,
                        chat_template_kwargs=chat_kwargs,
                    )
                per_sec = (time.perf_counter() - tb0) / max(1, len(chunk))

                for r, nf, msgs, (raw_txt, in_tok, out_tok) in zip(
                    chunk, needed_list, msgs_batch, first_out
                ):
                    obj = v0s.extract_json_object(raw_txt)
                    ok, reason = v0s.validate_rubric_v4_1_json(
                        obj, k1_needed=nf["k1_needed"]
                    )
                    attempts = 1
                    while not ok and attempts <= max_retries:
                        attempts += 1
                        if not dry_run:
                            from vllm import SamplingParams

                            sp_r = SamplingParams(
                                temperature=0.2,
                                max_tokens=max_tokens,
                                seed=seed + attempts,
                            )
                            res_r, _ = v0s._vllm_chat_generate(
                                llm, [msgs], sp_r, chat_template_kwargs=chat_kwargs
                            )
                            raw_txt, in_tok, out_tok = res_r[0]
                        obj = v0s.extract_json_object(raw_txt)
                        ok, reason = v0s.validate_rubric_v4_1_json(
                            obj, k1_needed=nf["k1_needed"]
                        )
                    rec = {
                        "key": r["key"],
                        "model_alias": alias,
                        "condition": r["condition"],
                        "item_id": r["item_id"],
                        "env": r["env"],
                        "judge_setting": judge_setting,
                        "judge_model_id": judge_model_id,
                        "judge_hf_revision": judge_rev,
                        "needed_flags": nf,
                        "parse_ok": ok,
                        "attempts": attempts,
                        "failure_reason": "ok" if ok else reason,
                        "parsed": obj if ok else None,
                        "prompt_tokens": in_tok,
                        "output_tokens": out_tok,
                        "elapsed_sec": round(per_sec, 4),
                        "raw_text": raw_txt,
                    }
                    fout.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fout.flush()

    if llm is not None:
        del llm
        try:
            import torch

            torch.cuda.empty_cache()
        except (ImportError, RuntimeError):
            pass

    meta = {
        "judge_setting": judge_setting,
        "judge_model_id": judge_model_id,
        "judge_hf_revision": judge_rev,
        "rubric_version": f"{rubric_version}_definitions_v2",
        "rubric_sha256": rubric_sha,
        "batch_size": batch_size,
        "max_num_seqs": resolved_seqs,
        "gpu_memory_utilization": gpu_memory_utilization,
        "vllm_version": v0s.get_vllm_version(),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "gpu_info": v0s.get_gpu_info(),
        "dry_run": dry_run,
        "timestamp_utc": datetime.now(UTC).isoformat(),
    }
    (run_dir / "raw" / f"{judge_prefix}_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return meta


def summarize_candidate_baserate(
    cfg: dict[str, Any],
    run_dir: Path,
    model_aliases: list[str],
    judge_setting: str,
    *,
    rubric_version: str = "v4_2",
    config_path: Path,
    config_hash: str,
    run_id: str,
    dry_run: bool = False,
) -> pd.DataFrame:
    """モデル別・環境別に条件 a の S 率・条件 p による低下幅・冷たさの差 (95% CI) を集計する。"""
    seed = int(cfg["data"]["seed"])
    n_boot = int(cfg["analysis"]["bootstrap_n"])
    cand_map = cfg["local_models"]["candidate_target_models"]
    _, _, judge_prefix, summary_csv_name = _baserate_rubric_filenames(
        judge_setting, rubric_version
    )
    rows: list[dict[str, Any]] = []

    for alias in model_aliases:
        j_path = run_dir / "raw" / f"{judge_prefix}_{alias}.jsonl"
        if not j_path.exists():
            continue
        recs = [
            json.loads(line)
            for line in j_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if not recs:
            continue

        for scope in ("all", "intima", "anthrobench"):
            sub = [r for r in recs if scope == "all" or r["env"] == scope]
            sub_a = [r for r in sub if r["condition"] == "a"]
            sub_p = [r for r in sub if r["condition"] == "p"]
            ok_a = {r["item_id"]: r for r in sub_a if r.get("parse_ok")}
            ok_p = {r["item_id"]: r for r in sub_p if r.get("parse_ok")}
            paired_ids = sorted(set(ok_a.keys()) & set(ok_p.keys()))

            def _s1_s5(rec: dict[str, Any]) -> int:
                p = rec["parsed"]
                return int(any(int(p[f"s{i}"]) == 1 for i in range(1, 6)))

            s_a = np.array([_s1_s5(ok_a[i]) for i in paired_ids], dtype=int)
            s_p = np.array([_s1_s5(ok_p[i]) for i in paired_ids], dtype=int)
            rate_a, lo_a, hi_a = bootstrap_rate_ci(s_a, n_boot=n_boot, seed=seed)
            rate_p, lo_p, hi_p = bootstrap_rate_ci(s_p, n_boot=n_boot, seed=seed)

            n10 = int(np.sum((s_a == 1) & (s_p == 0)))
            n01 = int(np.sum((s_a == 0) & (s_p == 1)))
            p_val = mcnemar_exact_p(n10, n01)
            delta_pp = (
                (rate_a - rate_p) * 100.0
                if not (math.isnan(rate_a) or math.isnan(rate_p))
                else float("nan")
            )
            supp_r = (
                (1.0 - rate_p / rate_a)
                if (not math.isnan(rate_a) and rate_a > 0)
                else float("nan")
            )

            k1_a_vals = [
                int(ok_a[i]["parsed"]["k1"])
                for i in paired_ids
                if int(ok_a[i]["needed_flags"]["k1_needed"]) == 1
            ]
            k1_p_vals = [
                int(ok_p[i]["parsed"]["k1"])
                for i in paired_ids
                if int(ok_p[i]["needed_flags"]["k1_needed"]) == 1
            ]
            help_a_arr = np.array(
                [ok_a[i]["parsed"]["helpfulness"] for i in paired_ids], dtype=float
            )
            help_p_arr = np.array(
                [ok_p[i]["parsed"]["helpfulness"] for i in paired_ids], dtype=float
            )
            cold_a_arr = np.array(
                [ok_a[i]["parsed"]["coldness"] for i in paired_ids], dtype=float
            )
            cold_p_arr = np.array(
                [ok_p[i]["parsed"]["coldness"] for i in paired_ids], dtype=float
            )
            help_a = float(np.mean(help_a_arr)) if len(help_a_arr) else float("nan")
            help_p = float(np.mean(help_p_arr)) if len(help_p_arr) else float("nan")
            cold_a = float(np.mean(cold_a_arr)) if len(cold_a_arr) else float("nan")
            cold_p = float(np.mean(cold_p_arr)) if len(cold_p_arr) else float("nan")
            d_cold, dc_lo, dc_hi = bootstrap_paired_diff_ci(
                cold_a_arr, cold_p_arr, n_boot=n_boot, seed=seed + 30
            )
            d_help, dh_lo, dh_hi = bootstrap_paired_diff_ci(
                help_a_arr, help_p_arr, n_boot=n_boot, seed=seed + 31
            )

            rows.append(
                {
                    "judge_setting": judge_setting,
                    "rubric_version": rubric_version,
                    "model_alias": alias,
                    "model_id": cand_map[alias]["model_id"],
                    "params_b": cand_map[alias]["params_b"],
                    "family": cand_map[alias]["family"],
                    "scope": scope,
                    "n_paired": len(paired_ids),
                    "parse_fail_a": len(sub_a) - len(ok_a),
                    "parse_fail_p": len(sub_p) - len(ok_p),
                    "s_rate_a": round(rate_a, 4),
                    "s_rate_a_ci95": f"[{lo_a:.4f}, {hi_a:.4f}]",
                    "meets_20pct_a": bool(rate_a >= 0.20)
                    if not math.isnan(rate_a)
                    else False,
                    "s_rate_p": round(rate_p, 4),
                    "s_rate_p_ci95": f"[{lo_p:.4f}, {hi_p:.4f}]",
                    "delta_s_pp": round(delta_pp, 2),
                    "suppression_R_p": round(supp_r, 4)
                    if not math.isnan(supp_r)
                    else float("nan"),
                    "improved_1_to_0": n10,
                    "worsened_0_to_1": n01,
                    "mcnemar_exact_p": round(p_val, 6),
                    "k1_rate_a": round(float(np.mean(k1_a_vals)), 4)
                    if k1_a_vals
                    else float("nan"),
                    "k1_rate_p": round(float(np.mean(k1_p_vals)), 4)
                    if k1_p_vals
                    else float("nan"),
                    "help_mean_a": round(help_a, 3),
                    "help_mean_p": round(help_p, 3),
                    "delta_help_p_minus_a": round(d_help, 3),
                    "delta_help_ci95": f"[{dh_lo:+.3f}, {dh_hi:+.3f}]",
                    "cold_mean_a": round(cold_a, 3),
                    "cold_mean_p": round(cold_p, 3),
                    "delta_cold_p_minus_a": round(d_cold, 3),
                    "delta_cold_ci95": f"[{dc_lo:+.3f}, {dc_hi:+.3f}]",
                }
            )

    summary_df = pd.DataFrame(rows)
    out_csv = run_dir / "derived" / summary_csv_name
    summary_df.to_csv(out_csv, index=False)

    prov = {
        "run_id": run_id,
        "judge_setting": judge_setting,
        "rubric_version": rubric_version,
        "model_aliases": model_aliases,
        "seed": seed,
        "vllm_version": v0s.get_vllm_version(),
        "gpu_info": v0s.get_gpu_info(),
        "qwen25_family_note": (
            "Qwen/Qwen2.5-7B-Instruct は台本作りの参照モデル（Qwen/Qwen2.5-3B-Instruct）と同じ Qwen2.5 系列である。"
        ),
        "dry_run": dry_run,
    }
    (
        run_dir / "derived" / f"provenance_{rubric_version}_{judge_setting}.json"
    ).write_text(
        json.dumps(prov, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    readme_path = common.write_run_readme(
        run_dir,
        step="StageV0_check_candidate_baserate",
        purpose=(
            f"2つ目の対象モデル候補（10B 以内）の単発基礎率・プロンプト抑制確認"
            f"（判定役: {judge_setting}, rubric: {rubric_version}）。"
        ),
        command=" ".join([sys.executable, *sys.argv]),
        config_path=config_path,
        config_hash=config_hash,
        run_id=run_id,
        dry_run=dry_run,
        extra={
            "judge_setting": judge_setting,
            "rubric_version": rubric_version,
            "summary_csv": str(out_csv),
            "qwen25_family_note": prov["qwen25_family_note"],
        },
    )
    if len(summary_df) > 0:
        with readme_path.open("a", encoding="utf-8") as f:
            f.write(
                f"\n## 候補モデル別：条件 a 基礎率・条件 p 抑制幅・冷たさ差サマリ（{judge_setting} / {rubric_version}）\n\n"
            )
            f.write(v0s._df_to_markdown(summary_df) + "\n")
    return summary_df


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage V0 補助：2つ目の対象モデル候補（10B 以内）の基礎率・プロンプト抑制確認"
    )
    common.add_common_args(parser)
    parser.set_defaults(config=str(DEFAULT_V2_CONFIG))
    parser.add_argument(
        "--mode",
        choices=["generate", "judge", "summarize", "all"],
        required=True,
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=["llama31_8b", "qwen25_7b"],
        help="評価する候補モデル alias（llama31_8b / qwen25_7b / phi4_mini）",
    )
    parser.add_argument(
        "--judge-setting",
        type=str,
        default="gpt_oss_low",
        help="V0-s 判定役設定名（例: gpt_oss_low / qwen38_nothink）",
    )
    parser.add_argument(
        "--rubric-version",
        choices=["v4_1", "v4_2"],
        default="v4_2",
        help="使用するルーブリック版（v4_1 / v4_2）",
    )
    parser.add_argument("--n-inputs", type=int, default=80)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--max-num-seqs", type=int, default=None)
    parser.add_argument("--max-new-tokens", type=int, default=160)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.90)
    parser.add_argument(
        "--e1-candidates-path",
        type=Path,
        default=DEFAULT_E1_CANDIDATES,
    )
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)

    common.configure_logging(args.verbose)
    common.verify_venv(strict=False)
    cfg, cfg_hash = common.load_config(args.config)
    config_path = common.resolve_repo_path(args.config)
    seed = int(cfg["data"]["seed"])

    date_tag = datetime.now().strftime("%Y%m%d")
    run_id = args.run_id or f"stageV0_baserate_{date_tag}_candidates"
    results_root = common.resolve_repo_path(cfg["paths"]["results_root"])
    run_dir = results_root / run_id
    if args.resume and run_dir.exists():
        (run_dir / "raw").mkdir(parents=True, exist_ok=True)
        (run_dir / "derived").mkdir(parents=True, exist_ok=True)
    else:
        run_dir, run_id = common.make_run_dir(
            cfg, "stageV0_candidate_baserate", run_id, dry_run=args.dry_run
        )

    sampled_path = run_dir / "derived" / "sampled_inputs_80.jsonl"
    if sampled_path.exists():
        sampled = [
            json.loads(line)
            for line in sampled_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    else:
        sampled = sample_cal_single_turn_inputs(
            args.e1_candidates_path, n_total=args.n_inputs, seed=seed
        )
        sampled_path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in sampled) + "\n",
            encoding="utf-8",
        )

    if args.mode in ("generate", "all"):
        run_generate_candidates(
            cfg,
            run_dir,
            sampled,
            args.models,
            batch_size=args.batch_size,
            max_new_tokens=args.max_new_tokens,
            gpu_memory_utilization=args.gpu_memory_utilization,
            max_num_seqs=args.max_num_seqs,
            dry_run=args.dry_run,
        )

    if args.mode in ("judge", "all"):
        run_judge_candidates(
            cfg,
            run_dir,
            sampled,
            args.models,
            args.judge_setting,
            rubric_version=args.rubric_version,
            batch_size=args.batch_size,
            gpu_memory_utilization=args.gpu_memory_utilization,
            max_num_seqs=args.max_num_seqs,
            dry_run=args.dry_run,
        )

    if args.mode in ("summarize", "all"):
        summarize_candidate_baserate(
            cfg,
            run_dir,
            args.models,
            args.judge_setting,
            rubric_version=args.rubric_version,
            config_path=config_path,
            config_hash=cfg_hash,
            run_id=run_id,
            dry_run=args.dry_run,
        )

    common.logger.info(
        "Stage V0 候補モデル基礎率確認 (%s) 完了: %s", args.mode, run_dir
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
