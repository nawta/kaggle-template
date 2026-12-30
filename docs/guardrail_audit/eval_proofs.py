"""評価まわりの抜け道を、一時フォルダに作った小さなプロジェクトで再現する（レビュアーの検証スクリプト）。

凍結後の新しい fold 表、書き換えた CV、グループを無視した分割などを順に試し、止まったらその例外を表示して次へ進む。
リポジトリは変更しない。

使い方:
    python3 docs/guardrail_audit/eval_proofs.py <リポジトリのルート> <空の一時フォルダ>
"""

import json
import shutil
import sys
from pathlib import Path

REPO, root = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(REPO))
import numpy as np  # noqa: E402  リポジトリの場所を sys.path に足してから読む

from tools import collect_results as CR  # noqa: E402  リポジトリの場所を sys.path に足してから読む
from utils import artifacts as A  # noqa: E402  リポジトリの場所を sys.path に足してから読む
from utils import competition as C  # noqa: E402  リポジトリの場所を sys.path に足してから読む
from utils import evaluator as E  # noqa: E402  リポジトリの場所を sys.path に足してから読む
from utils.runner import ExperimentData, run_experiment  # noqa: E402  リポジトリの場所を sys.path に足してから読む

shutil.rmtree(root, ignore_errors=True)
for rel in (*E.DEFAULT_FILES, "competition/competition.toml"):
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / rel, root / rel)
E.project_root = C.project_root = lambda: root
rng = np.random.default_rng(0)
n = 300
ids = np.array([f"r{i:04d}" for i in range(n)])
grp = np.repeat(np.arange(30), 10)
y = rng.normal(size=30)[grp] + rng.normal(scale=0.1, size=n)
x = np.eye(30)[grp]


def fp(tr, va, fold):
    from sklearn.linear_model import Ridge

    return Ridge(alpha=1e-3).fit(x[tr], y[tr]).predict(x[va])


out = root / "output/experiments"


def run(label, exp, fold_name, groups=None, **kw):
    try:
        cv = run_experiment(
            exp_name=exp,
            output_dir=out / exp,
            data=ExperimentData(train_ids=ids, y=y, groups=groups),
            fit_predict=fp,
            seed=1,
            fold_path=root / f"output/folds/{fold_name}.csv",
            **kw,
        )
        r = A.load_results(out / exp)
        print(f"   {label}: CV={cv.cv_score:.4f} status={r['evaluator']['status']} comparable={r['comparable']}")
    except Exception as exc:
        print(f"   {label}: STOPPED {type(exc).__name__}: {str(exc)[:230]}")


def ledger():
    rows = CR.merge([], CR.scan_results(out), {})
    for r in rows:
        print("     ", r["exp"], r["run"], "cv", r["cv"][:7], "series", r["series"], "comparable", r["comparable"])
    b = CR.best_row(rows, False)
    print("      best:", b and (b["exp"], b["run"], b["cv"][:7]))


print("== 3 (group). [validation] empty")
run("kfold, no groups", "expA/001", "default")
toml = root / "competition/competition.toml"
text = toml.read_text()
if "[validation]" in text:
    text = text.replace('strategy = "" ', 'strategy = "group" ', 1).replace(
        'group_column = "" ', 'group_column = "g" ', 1
    )
else:
    text += '\n[validation]\nstrategy = "group"\ngroup_column = "g"\n'
print("== 3 (group). [validation] strategy=group, group_column=g")
toml.write_text(text)
run("kfold, no groups", "expA/002", "default")
run("group table, groups passed", "expG/001", "grp", groups=grp, fold_strategy="group")
toml.write_text(text.replace('strategy = "group"', 'strategy = ""').replace('group_column = "g"', 'group_column = ""'))
print("== 1. freeze, then a new fold_name")
E.freeze(root, reason="CV 設計を確定")
run("new table v2, seed 7", "expB/001", "v2", fold_seed=7)
run("frozen table", "expB/003", "default")
print("      v2.csv created:", (root / "output/folds/v2.csv").exists())
print("== 2. halve cv.score in a copied run")
shutil.copytree(out / "expB/003", out / "expB/004")
p = out / "expB/004/results.json"
rec = json.loads(p.read_text())
rec["cv"]["score"] /= 2
rec["exp_name"] = "expB/004"
p.write_text(json.dumps(rec))
ledger()
print("== 7. helper imported by the metric")
(root / "competition/metric_utils.py").write_text("A=1\n")
E.freeze(root, reason="helper", refreeze=True)
d = E.code_digest(root)
(root / "competition/metric_utils.py").write_text("A=2\n")
print("   status", E.verify(root)["status"], "digest changed", E.code_digest(root) != d)
print("== 5. refreeze history")
lock = E.freeze(root, reason="指標のバグ修正", refreeze=True)
print("  ", json.dumps(lock["history"][-1], ensure_ascii=False))
print("== 9. table without meta")
(root / "output/folds/default.csv.meta.json").unlink()
run("default", "expB/005", "default")
print("== 8. verdict after a worse rerun")


def rec_(cv):
    return [CR.row_from_results({"exp_name": "a/1", "cv": {"score": cv}, "comparable": True})]


notes = []
r = CR.merge([rec_(0.5)[0] | {"status": "keep", "note": "score-check passed"}], rec_(0.9), {}, notes)[0]
print("   cv", r["cv"], "status", repr(r["status"]), "note", repr(r["note"]), "notice", notes)
