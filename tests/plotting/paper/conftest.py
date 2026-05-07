# tests/plotting/paper/conftest.py
"""Synthetic log-directory fixtures for paper extractor tests.

The fixtures (`make_old_layout`, `make_new_layout`) were lifted to
`tests/plotting/conftest.py` so ablation modules (reset_memory/, etc.)
can reuse them. This file is now a thin re-export to preserve the
original import location for any code that referenced it directly.
"""
from __future__ import annotations

# Re-export from the shared conftest so existing tests under tests/plotting/paper/
# continue to find these fixtures via pytest's normal upward-search behaviour.
# (No code change needed in those tests; pytest collects fixtures from every
# conftest.py on the path, with this file being a no-op.)
