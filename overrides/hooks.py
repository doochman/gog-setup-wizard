"""MkDocs hook: expose the package version to templates as ``config.extra.version``."""

import re
from pathlib import Path


def on_config(config):
    root = Path(config.config_file_path).parent
    init = (root / "src/gog_companion/__init__.py").read_text(encoding="utf-8")
    config.extra["version"] = re.search(r'__version__ = "(.+?)"', init)[1]
    return config
