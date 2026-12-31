# Development

```console
pip install -e . pytest
pytest
```

To release, set the version in `pyproject.toml` and publish a GitHub release with
the tag `v<version>`. The [release workflow](../.github/workflows/release.yml)
builds the package, tests it and uploads it to PyPI.

[`record_demo.py`](record_demo.py) records the demo.
