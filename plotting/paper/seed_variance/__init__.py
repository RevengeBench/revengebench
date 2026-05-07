"""Benchmark noise analysis from 5-seed Gemma 4 31B sweep.

per_simulation data extracted from logs/gemma_4_31b_full_pool_20260429_211132-gemma_4_31b/
across all rounds. traces.json is located at <R>/traces.json within each round_<R>.tar.gz.
No fallback path needed: all rounds 0..5 contain traces.json at the canonical location.
"""
