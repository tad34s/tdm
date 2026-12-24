from tdm.tests.utils import Tdm


def test_bootstrap_on_use(home, adopted_repo, tdm: Tdm):
    """Test bootstrap script runs when switching profiles"""
    profile = "linux-dev"

    # Switch profile with bootstrap
    tdm.ok("use", profile, "--bootstrap")

    # Verify bootstrap ran
    assert (home / "bootstrap_ran_linux").exists()


def test_use_invalid_profile(home, adopted_repo, tdm: Tdm):
    """Test switching to non-existent profile"""
    result = tdm.fail("use", "non-existent-profile")
    assert "No such profile" in result.output or "Profile not found" in result.output
