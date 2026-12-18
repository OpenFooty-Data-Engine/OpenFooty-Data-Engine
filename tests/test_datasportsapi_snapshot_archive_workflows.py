from pathlib import Path


def test_datasportsapi_snapshot_workflows_archive_append_only_without_push_triggers():
    root = Path(__file__).parents[1]
    feature = (root / ".github/workflows/collect-datasportsapi-feature-snapshots.yml").read_text()
    statistics = (root / ".github/workflows/collect-datasportsapi-fixture-statistics.yml").read_text()
    for workflow in (feature, statistics):
        assert "workflow_dispatch:" in workflow
        assert "schedule:" not in workflow
        assert "Retired: DataSportsAPI free trial ended with HTTP 402" in workflow
        assert "contents: write" in workflow
        assert "datasportsapi-feature-snapshot-archive" in workflow
        assert "git worktree add" in workflow
        assert 'push origin "HEAD:$ARCHIVE_BRANCH"' in workflow
        assert 'fetch origin "$ARCHIVE_BRANCH:refs/remotes/origin/$ARCHIVE_BRANCH"' in workflow
        assert 'git worktree add --detach "$archive_path" HEAD' in workflow
        assert 'checkout --orphan "$ARCHIVE_BRANCH"' in workflow
        assert 'git -C "$archive_path" rm -rf .' in workflow
        assert "if [ -e \"$target\" ]" in workflow
        assert "GITHUB_RUN_ID" in workflow
        assert "push:" not in workflow
    assert "standings-squad" in feature
    assert "data/feature_snapshots/datasportsapi" in feature
    assert "match-statistics" in statistics
    assert "data/feature_snapshots/datasportsapi_statistics" in statistics
