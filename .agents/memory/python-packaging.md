---
name: Python packaging in the workspace
description: Python package discovery needs to be constrained because the workspace contains multiple top-level directories.
---

When adding Python dependencies through the package manager, configure setuptools with an explicit module or package list for the Python project.

**Why:** Automatic flat-layout discovery sees the surrounding JavaScript workspace directories and can prevent dependency installation.

**How to apply:** Keep the Python project’s `pyproject.toml` discovery configuration explicit before installing or syncing Python packages.