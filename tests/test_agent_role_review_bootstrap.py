from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REVIEW_SCRIPT = ROOT / "scripts" / "agent_roles" / "pr_review.py"


def test_role_review_script_bootstraps_repository_root_before_package_import():
    source = REVIEW_SCRIPT.read_text(encoding="utf-8")
    root_setup = source.index("_REPOSITORY_ROOT = Path(__file__).resolve().parents[2]")
    path_insert = source.index("sys.path.insert(0, str(_REPOSITORY_ROOT))")
    role_contract_import = source.index(
        "from scripts.cloud_agent.role_contract import Action,Role,permits"
    )
    assert root_setup < path_insert < role_contract_import
