"""生成物只能写 LF：仓库按 ``text=auto eol=lf`` 存储。

Windows 上 ``csv.writer`` 默认以 ``\\r\\n`` 结尾、``Path.write_text`` 默认按
``os.linesep`` 换行，于是重跑后产物被 git 标记为已修改，而 ``git diff`` 为空
（内容相同、只有换行不同）。这里逐项锁住写出端的换行符。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

from realmlp_repro.utils import append_result, write_json

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_script(name: str) -> ModuleType:
    """把 ``scripts/<name>.py`` 当模块加载（``scripts`` 不是包）。"""
    path = REPO_ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def assert_lf_only(path: Path, *, trailing_newline: bool = True) -> None:
    raw = path.read_bytes()
    assert b"\r" not in raw, f"{path.name} 写出了 CR"
    if trailing_newline:
        assert raw.endswith(b"\n"), f"{path.name} 末尾缺少换行"


def test_write_json_uses_lf(tmp_path: Path) -> None:
    target = tmp_path / "run.json"
    write_json(target, {"experiment_id": "a/b/c/full/s0", "status": "ok"})
    assert_lf_only(target, trailing_newline=False)


def test_append_result_uses_lf_on_new_file(tmp_path: Path) -> None:
    target = tmp_path / "runs.csv"
    append_result(target, {"experiment_id": "a", "status": "ok"})
    append_result(target, {"experiment_id": "b", "status": "ok"})
    assert_lf_only(target)
    assert len(target.read_text(encoding="utf-8").splitlines()) == 3


def test_ablation_table_uses_lf(tmp_path: Path) -> None:
    module = load_script("make_ablation")
    table = [
        {
            "dataset": "bank-marketing",
            "variant": "full",
            "n": 3,
            "error_mean": 0.205,
            "error_std": 0.001,
            "delta_vs_full": 0.0,
            "delta_std": 0.0,
            "n_worse": 0,
        }
    ]
    target = tmp_path / "ablation_table.csv"
    module.write_table(table, target)
    assert_lf_only(target)


def test_e5_table_and_markdown_use_lf(tmp_path: Path) -> None:
    module = load_script("make_e5")
    table = [
        {
            "dataset": "bank-marketing",
            "task": "classification",
            "model": "xgb",
            "seed": 0,
            "td_error": 0.207,
            "d_error": 0.208,
            "delta_d_minus_td": 0.001,
            "relative_pct": 0.5,
            "td_time_s": 3.1,
            "d_time_s": 4.2,
            "td_better": True,
        }
    ]
    csv_target = tmp_path / "e5_table.csv"
    md_target = tmp_path / "e5_table.md"
    module.write_csv(table, csv_target)
    module.write_markdown(table, md_target)
    assert_lf_only(csv_target)
    assert_lf_only(md_target)
