"""The android job of ci.yml keeps what its tests download, so it rarely asks Maven Central."""

from pathlib import Path

import yaml

CI = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml"


def test_the_android_tests_have_a_cache_of_their_own() -> None:
    steps = yaml.safe_load(CI.read_text(encoding="utf-8"))["jobs"]["android"]["steps"]
    java = next(s for s in steps if s.get("uses", "").startswith("actions/setup-java@"))
    # Its key is shared with android-test-build.yml, which saves it without the test libraries.
    assert "cache" not in java["with"]
    cache = next(s for s in steps if s.get("uses", "").startswith("actions/cache@"))
    assert "~/.gradle/caches" in cache["with"]["path"]
    assert "~/.m2/repository/org/robolectric" in cache["with"]["path"]
