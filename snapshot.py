"""Create or verify local, allowlisted, versioned snapshots. Python standard library."""
import argparse
import hashlib
import json
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKUPS = ROOT / "backups"
ORIGINAL = """survivor.py research.py v2_research.py v2_validation.py
v3_regime_research.py v4_survival_stress.py v5_fortress.py v6_multiasset.py
BTCUSD_COINBASE_4H_2021_2025.csv BTCUSD_COINBASE_4H_2026_JAN_JUL.csv
ETHUSD_COINBASE_4H_2021_2026_JUL.csv READ_ME_FIRST.txt START_RESEARCH.bat
SURVIVOR_5YEAR_REPORTS.zip SURVIVOR_V2_VALIDATION.zip SURVIVOR_V6_REPORTS.zip
v3_regime_results.csv v4_gap_results.csv v4_survival_results.csv
v5_fortress_results.csv v6_multiasset_results.csv""".split()
REPORTS = [f"reports/{prefix}_{kind}.csv" for prefix in
           [*(f"coinbase_baseline_{x}" for x in (2021, 2022, 2023, 2024, 2025, "continuous")),
            "v2_validation_2021_2025_continuous", "v2_validation_2026_Jan_Jul"]
           for kind in ("equity", "trades")]
FOUNDATION = """AGENTS.md PROJECT_STATE.md ROADMAP.md CHANGELOG.md RESEARCH_LOG.md
RISK_REGISTER.md README.md requirements-lock.txt snapshot.py tests/test_risk.py
tests/test_data.py tests/test_recovery.py""".split()


DEVELOPMENT = """DECISION_LOG.md DEVELOPMENT_LOG.md legacy_recovery.py offline_ledger.py
trial_risk.py tests/test_offline_ledger.py cost_diagnostic.py reports/f62_cost_diagnostic.csv""".split()


RESERVATIONS = ['shared_simulation.py', 'tests/test_shared_simulation.py']


HOURLY = ['hourly_study.py', 'reports/h63_hourly.json']


STOPPED = ['hourly_stop_replay.py', 'tests/test_hourly_stop_replay.py', 'reports/h64_stopped_replay.json']


PIVOT = ['pivot_study.py', 'industry_monthly_1988_2019.csv', 'reports/p65_results.json', 'CANDIDATE_REGISTRY.md']


ETF = ['etf_rotation_study.py','etf_attribution.py','etf_prices_1999_2019.csv','etf_bill_2001_2019.json','reports/e66_results.json','reports/e66_attribution.json','ETF_RESEARCH_E66.md']


TREND = ['research_batch.py','trend_inputs_2006_2019.csv','reports/t67_batch.json','tests/test_research_batch.py']


FRESH = ['development_update.py','coverage_audit.py','freshness_replay.py','freshness_robustness.py','DATA_COVERAGE.md','dataset_coverage.json','tests/test_freshness.py','reports/f68_results.json','reports/f68_robustness.json'] + [f'development_cache/{s}_2019-12-31_2026-08-01.csv' for s in ('SPY','IEF','DBC','DGS1MO')]


ECON = ['exposure_economics.py','reports/s69_economics.json']


SELECTION = ['monthly_selection.py','reports/s70_selection.json']


REVERSAL = ['monthly_reversal.py','reports/s71_reversal.json']


WALK_FORWARD = ['walk_forward_models.py','research_runner.py','s72_study.json','tests/test_walk_forward_models.py','reports/s72_walk_forward.json','reports/s72_batch.json']


VOLATILITY = ['volatility_study.py','s73_study.json','tests/test_volatility_study.py','reports/s73_volatility.json']


CARRY = ['carry_study.py','s74_study.json','tests/test_carry_study.py','carry_development_2011_2026.csv','reports/s74_carry.json']


BASIS = ['basis_study.py','s77_study.json']


PORTABLE = [
    'offline_app.py', 'SURVIVOR_OFFLINE.cmd', 'KNOWLEDGE_BASE.md', 'tests/test_offline_app.py',
    'basis_development_2021_2026.csv', 'reports/s77_basis.json',
] + ['manifests/'+name+'.json' for name in (
    's71-research-20261208T183122186985Z', 's72-framework-20261208T183944984734Z',
    's73-volatility-20261208T184634765271Z', 's74-carry-20261208T190134395497Z',
)]


STABLE = PORTABLE + ['manifests/s78-portable-20261208T195215727838Z.json']


def digest(data):
    return hashlib.sha256(data).hexdigest()


def local(path):
    if path.resolve() != path or not path.is_relative_to(ROOT):
        raise ValueError(f"Path outside scope or redirected: {path}")
    return path


def verify(folder, compare):
    local(folder)
    if folder.parent != BACKUPS:
        raise ValueError("Select one snapshot inside backups")
    archive = local(folder / "project.zip")
    manifest = json.loads(local(folder / "manifest.json").read_text(encoding="utf8"))
    members = manifest["files"]
    valid_sets = [set(ORIGINAL + REPORTS), set(ORIGINAL + REPORTS + FOUNDATION),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION + REVERSAL),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION + REVERSAL + WALK_FORWARD),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION + REVERSAL + WALK_FORWARD + VOLATILITY),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION + REVERSAL + WALK_FORWARD + VOLATILITY + CARRY),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION + REVERSAL + WALK_FORWARD + VOLATILITY + CARRY + BASIS),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION + REVERSAL + WALK_FORWARD + VOLATILITY + CARRY + BASIS + PORTABLE),
                  set(ORIGINAL + REPORTS + FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION + REVERSAL + WALK_FORWARD + VOLATILITY + CARRY + BASIS + STABLE)]
    if set(members) not in valid_sets or digest(archive.read_bytes()) != manifest["archive_sha256"]:
        raise ValueError("Archive digest or manifest file list mismatch")
    with tempfile.TemporaryDirectory(dir=BACKUPS) as tmp, zipfile.ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted(members):
            raise ValueError("Unexpected or duplicate archive member")
        for name, expected in members.items():
            restored = Path(tmp) / name
            restored.parent.mkdir(exist_ok=True, parents=True)
            restored.write_bytes(z.read(name))
            if digest(restored.read_bytes()) != expected:
                raise ValueError(f"Restore mismatch: {name}")
            if compare and digest(local(ROOT / name).read_bytes()) != expected:
                raise ValueError(f"Working file differs: {name}")
    print(f"Verified disk restore of {len(members)} files: {folder.name}")


def create(baseline=False):
    local(BACKUPS).mkdir(exist_ok=True)
    names = ORIGINAL + REPORTS + ([] if baseline else FOUNDATION + DEVELOPMENT + RESERVATIONS + HOURLY + STOPPED + PIVOT + ETF + TREND + FRESH + ECON + SELECTION + REVERSAL + WALK_FORWARD + VOLATILITY + CARRY + BASIS + STABLE)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    name = ("baseline-" if baseline else "s79-stable-") + stamp
    # Publish only after restore verification. A prior snapshot is never opened for write.
    with tempfile.TemporaryDirectory(dir=BACKUPS) as tmp:
        staging = Path(tmp)
        archive = staging / "project.zip"
        hashes = {}
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED) as z:
            for item in names:
                data = local(ROOT / item).read_bytes()
                hashes[item] = digest(data)
                z.writestr(item, data)
        manifest = {"files": hashes, "archive_sha256": digest(archive.read_bytes())}
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
        verify(staging, True)
        # Move verified files as one directory; Windows rename fails if destination exists.
        staging.rename(BACKUPS / name)
    print(name, manifest["archive_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["create", "verify"])
    parser.add_argument("snapshot", nargs="?")
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args()
    if args.action == "create":
        create()
    else:
        if not args.snapshot:
            parser.error("provide the name of the snapshot to verify")
        verify(BACKUPS / args.snapshot, args.compare)
