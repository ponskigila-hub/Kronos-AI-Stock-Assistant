"""Keep test runs out of the real assistant_data/ folder. Runs before any test imports assistant.config."""
import os
import tempfile

_dir = tempfile.mkdtemp(prefix="kronos-tests-")
os.environ["KRONOS_DATA_DIR"] = _dir
os.environ["KRONOS_DATABASE_PATH"] = os.path.join(_dir, "kronos.db")
