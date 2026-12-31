# Exclude smoke tests from default collection unless explicitly targeted.
# Run the smoke suite: uv run pytest tests/smoke/ -v


def pytest_ignore_collect(collection_path, config):
    """Skip tests/smoke/ unless it was explicitly passed as an argument."""
    if "smoke" in collection_path.parts:
        explicit = any("smoke" in str(a) for a in config.invocation_params.args)
        if not explicit:
            return True
