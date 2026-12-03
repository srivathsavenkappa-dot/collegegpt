"""Deployment entry point for the Dr. HNNCE website."""
from pathlib import Path

entry = Path(__file__).with_name("official_app.py")
exec(compile(entry.read_text(encoding="utf-8"), str(entry), "exec"))
