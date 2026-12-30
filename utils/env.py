from dataclasses import dataclass, field
from pathlib import Path


def _project_root() -> Path:
    return Path(__file__).parent.parent


@dataclass
class EnvConfig:
    input_dir: str = field(default_factory=lambda: str(_project_root() / "input"))
    output_dir: str = field(default_factory=lambda: str(_project_root() / "output"))
    exp_output_dir: str = field(default_factory=lambda: str(_project_root() / "output" / "experiments"))
    # 全実験で共有する fold 表の置き場所（utils/folds.py）
    folds_dir: str = field(default_factory=lambda: str(_project_root() / "output" / "folds"))
