
from pathlib import Path

from core.param_store import load_param_defs, build_default_param_values
from core.scenario_compiler_v1 import compile_scenario_v1


def test_scenario_compiler_v1_creates_store(tmp_path):
    # Use a copy of repo structure into tmp_path to avoid polluting source
    # Here we just point to the repo root (this file lives in repo tests), but run with small cap.
    repo_root = Path(__file__).resolve().parents[1]

    # load params default
    primary = repo_root / "demo_inputs" / "params" / "Param_Master_CoreSoft59_D2Com_YenLac_V5_0_2_Clear_2025-12-26.xlsx"
    addon = repo_root / "demo_inputs" / "params" / "Param_Master_Threshold_AddOn_D2Com_YenLac_V5_0_2_2025-12-27.xlsx"
    defs, _ = load_param_defs(repo_root, primary, [addon])
    vals = build_default_param_values(defs)

    # compile with tiny cap
    res = compile_scenario_v1(repo_root, vals, run_label="TEST", cap_houses=80)

    store = Path(res.store_root)
    assert (store / "data" / "event_store" / "event_log.jsonl").exists()
    assert (store / "data" / "event_store" / "event_log_hashchain.jsonl").exists()
    assert (store / "data" / "master" / "hard" / "finance_ledger.csv").exists()
    assert (store / "data" / "audit" / "consent_risk.jsonl").exists()
