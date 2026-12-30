"""Bash のガード（.claude/hooks/guard_bash.py）の判定を、関数を直接呼んで確かめる。

フックとして起動したときの入出力（標準入力の JSON、ask の出力、文字コード）は tests/test_hooks.py が
確かめる。ここでは「どのコマンドで確認を求め、どのコマンドを通すか」の一覧を持つ。
一覧に足すときは、止めたい理由（何が取り消せないのか）か、止めたくない理由（日常の操作）を横に書く。
"""

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / ".claude" / "hooks" / "guard_bash.py"
FROZEN = [
    "competition/metric.py",
    "utils/cv.py",
    "utils/folds.py",
    "utils/artifacts.py",
    "utils/runner.py",
    "output/folds/default.csv",
]


def load():
    spec = importlib.util.spec_from_file_location("guard_bash", HOOK)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = load()


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """生データ・評価器・fold 表・ツールがそろった、凍結済みのプロジェクト。"""
    root = tmp_path_factory.mktemp("project")
    for name in ("input/demo", "utils", "competition", "output/folds", "tools", "experiments/exp001_x", "logs", "docs"):
        (root / name).mkdir(parents=True)
    files = ("input/demo/train.csv", "utils/cv.py", "utils/folds.py", "competition/metric.py")
    for name in (*files, "output/folds/default.csv", "tools/submit.py"):
        (root / name).write_text("x")
    return root


def ask(command, project, cwd=None, frozen=FROZEN, root=None):
    return G.decide(command, frozen, root or project, cwd or project)


# ---- 変数・波括弧・ループ・xargs を通した間接的な書き方 -----------------------------------

ASK_INDIRECT = [
    "d=input; rm -rf $d",
    'd=input && rm -rf "$d"',
    "export D=input/demo; rm -rf $D",
    "D=input/demo\nrm -rf ${D}/train.csv",
    "rm -rf {input,output}",
    "rm -rf ./{input,tmp}/demo",
    "for f in input/demo/*; do rm $f; done",
    'for f in input/demo/*.csv; do sed -i s/a/b/ "$f"; done',
    "for d in *; do rm -rf $d; done",
    "ls input/demo | xargs rm",
    "find input -name '*.csv' | xargs rm -f",
    "find input -name '*.csv' -print0 | xargs -0 rm",
    'find input -type f | while read f; do rm "$f"; done',
    "( find input -type f ) | xargs rm",
    "python -mtools.submit out/sub.csv -m x --execute",
    "python -c \"import sys; from tools.submit import main; sys.argv=['x','f.csv','-m','m','--execute']; main()\"",
    "f=utils/cv.py; sed -i s/a/b/ $f",
    "OUT=input/demo/x.csv; echo x > $OUT",
    "for f in utils/*.py; do echo x >> $f; done",
    "CMD='kaggle competitions submit demo -f s.csv -m x'; bash -c \"$CMD\"",
    "CMD='kaggle competitions submit demo -f s.csv -m x'; eval $CMD",
    "T=submit-execute; make $T FILE=a MSG=b",
]
PASS_INDIRECT = [
    "d=output/tmp; rm -rf $d; ls input",
    "for f in input/demo/*.csv; do head -1 $f; done",
    "ls input | xargs wc -l",
    'find input -name "*.zip" | xargs -I{} unzip {} -d /tmp/x',
    "rm -rf {output,tmp}/cache",
    "OUT=output/x.csv; python make.py > $OUT",
    'rm -rf "$TMPDIR/work"',
    'rm -rf "$TMPDIR/work" && ls input/',
    "cat list.txt | xargs rm",
    "ls output/experiments | xargs -I{} rm -rf output/experiments/{}/tmp",
    "for f in output/experiments/*/001; do rm -rf $f/tmp; done",
    "find input -type f | wc -l; rm -rf tmp",
    "ls input; cat x | xargs rm",
    "grep -l foo experiments/*/pipeline.py | xargs sed -i s/a/b/",
    "export WANDB_MODE=disabled; python -m experiments.exp001_x.run exp=001",
    "N=001; make train EXP=exp001_x NUM=$N",
]

# ---- 2回目のレビューで見つかった抜け道（ASK）と、止めすぎ（PASS）-----------------------------

ASK_REVIEWED = [
    # C1: コメントとヒアドキュメント
    "ls  # don't forget\nrm -rf input",
    "echo start # it's fine\nkaggle competitions submit demo -f s.csv -m x",
    "cat <<EOF\nit's a note\nEOF\nrm -rf input",
    "cat <<'EOF' > /tmp/note.txt\ndon't\nEOF\nrm -rf input/demo",
    "bash <<EOF\nrm -rf input\nEOF",
    "bash -s -- a <<'EOF'\nkaggle competitions submit demo -f s.csv -m x\nEOF",
    "python - <<'EOF'\nimport shutil\nshutil.rmtree('input')\nEOF",
    "python <<EOF\nfrom kaggle import api\napi.competition_submit('s.csv', 'm', 'demo')\nEOF",
    "cat <<EOF | bash\nrm -rf input/demo\nEOF",
    "bash <<< 'rm -rf input'",
    "echo \"it's\nrm -rf input",  # 閉じていない引用符
    "cat > /tmp/run.sh <<'EOF'\nkaggle competitions submit demo -f s.csv -m x\nEOF\nbash /tmp/run.sh",
    "cat > /tmp/clean.py <<'EOF'\nimport shutil\nshutil.rmtree('input')\nEOF\npython /tmp/clean.py",
    # C2: いまのディレクトリの追跡
    "git -C /tmp status && rm -rf input",
    "(cd /tmp && ls); rm -rf input",
    "cd /tmp | cat; rm -rf input",
    "cd /tmp & rm -rf input",
    "cd /nonexistent; rm -rf input",
    "cd /tmp\nrm -rf input",
    "pushd /tmp; ls; popd; rm -rf input",
    "cd -P input/demo && rm train.csv",
    "cd -- input/demo && rm train.csv",
    "builtin cd input/demo && rm train.csv",
    "if cd input/demo; then rm train.csv; fi",
    "cd input && cd demo && rm train.csv",
    "pushd input/demo && rm train.csv",
    "cd utils && sed -i s/a/b/ cv.py",
    # C4: モジュールの指定のしかた
    "python -mtools.submit out/sub.csv -m x --execute",
    "python -Imtools.submit out/sub.csv -m x --execute",
    "python -I -m tools.submit out/sub.csv -m x --execute",
    "python -um tools.push_kaggle kernel --execute",
    "python -m kaggle competitions submit demo -f s.csv -m x",
    "python -mkaggle datasets version -p x -m u",
    "python -W ignore -m tools.submit a.csv -m x --execute",
    "cd tools && python submit.py a.csv -m x --execute",
    "cd tools; python ./submit.py a.csv -m x --execute",
    # W2: 消す・書き換えるコマンドのいろいろ
    "rm -rf $(ls -d input/*)",
    "rm $(find input -name '*.csv')",
    'rm -rf "$(pwd)/input"',
    "rm -rf `pwd`/input",
    "FILES=$(find input -type f); rm $FILES",
    "for f in $(find input -name '*.csv'); do rm $f; done",
    'while read f; do rm "$f"; done < <(find input -type f)',
    "diff <(rm -rf input) /dev/null",
    "tee >(cat > input/demo/x.csv) < /tmp/a",
    "find input -name '*.csv' -exec sh -c 'rm \"$1\"' _ {} \\;",
    "find . -name '*.csv' -delete",
    "find . -name '*.csv' | xargs rm",
    "find . -path './input/*' -delete",
    "find -L . -type f -delete",
    "find . -not -name '*.py' -delete",
    "find . -name '*.py' -exec sed -i s/a/b/ {} +",
    "find utils -name '*.py' | xargs sed -i s/a/b/",
    "git ls-files '*.py' | xargs sed -i 's/a/b/'",
    "git ls-files | xargs perl -pi -e 's/a/b/'",
    "grep -rl foo . | xargs sed -i s/foo/bar/g",
    "git grep -l foo | xargs sed -i s/foo/bar/",
    "git reset --hard",
    "git reset --hard HEAD~1",
    "git checkout .",
    "git checkout -- .",
    "git restore .",
    "git restore utils",
    "git checkout -f",
    "git apply /tmp/x.patch",
    "git rm utils/cv.py",
    "patch -p1 < /tmp/x.diff",
    "cp -r /tmp/utils .",
    "cp -r /tmp/new/. .",
    "rsync -a /backup/ .",
    "rsync -a --delete /backup/input/ input/",
    "awk -i inplace '{print}' utils/cv.py",
    "gzip input/demo/train.csv",
    "sort -o input/demo/train.csv input/demo/train.csv",
    "tar czf /tmp/a.tgz --remove-files input",
    "zip -m /tmp/a.zip input/demo/train.csv",
    "unzip -o /tmp/a.zip -d input/demo",
    "tar xzf /tmp/a.tgz -C input/demo",
    "curl -o input/demo/train.csv https://example.com/x",
    "wget -O input/demo/train.csv https://example.com/x",
    "wget -P input/demo https://example.com/x",
    "python -c \"import shutil; shutil.rmtree('input')\"",
    "python -c \"import os; os.system('rm -rf input')\"",
    "python -c \"import subprocess; subprocess.run(['rm', '-rf', 'input'])\"",
    "python -c \"import os; os.remove('utils/cv.py')\"",
    "python -c \"from pathlib import Path; Path('input/demo/train.csv').unlink()\"",
    "python -c \"import kagglehub; kagglehub.dataset_upload('me/x', 'dir')\"",
    "python -c \"p='input/demo/train.csv'; open(p, 'w').write('x')\"",
    "echo 'kaggle competitions submit demo -f s.csv -m x' | bash",
    "echo 'rm -rf input' | sh",
    "echo 'rm -rf input' > /tmp/x.sh; bash /tmp/x.sh",
    "ssh host 'kaggle competitions submit demo -f s.csv -m x'",
    "tmux send-keys 'kaggle c submit demo -f s.csv -m x' Enter",
    "docker compose exec kaggle kaggle datasets create -p x",
    "docker compose run --rm kaggle python -m tools.submit a.csv -m x --execute",
    "export ARGS=--execute; make submit FILE=a.csv MSG=x",
    "EXP='x --execute' make push-code",
    "make submit FILE=--execute ARGS=a.csv MSG=x",
    "ARGS='--train x --force' make folds",
    "sudo rm -rf input",
    "rm -rf */demo",
    "rm */*/*.csv",
    "rm -rf **/*.csv",
    "rm -rf o*",
    "python -c \"from pathlib import Path; [p.unlink() for p in Path('input').rglob('*.csv')]\"",
    "python -c \"import glob, os; [os.remove(f) for f in glob.glob('**/*.csv', recursive=True)]\"",
    "python -c \"import shutil; [shutil.rmtree(n) for n in ['input', 'tmp']]\"",
    "xargs -a list.txt -I{} mv {} input/",
    "rm -rf ~/../..",
]
PASS_REVIEWED = [
    # W8: 止めなくてよいもの
    "grep -rn rm utils/",
    "rm -f *.csv",
    "rm -f *.py *.log",
    "rm -rf */__pycache__ **/*.pyc",
    "rm -rf experiments/*/tmp",
    "python -c \"from pathlib import Path; [p.unlink() for p in Path('output/tmp').glob('*.py')]\"",
    "python -c \"import glob, os; [os.remove(f) for f in glob.glob('**/*.pyc', recursive=True)]\"",
    "python - <<'PY'\nfrom pathlib import Path\np = Path('experiments/exp001_x/pipeline.py')\ns = p.read_text().replace('utils/cv.py', 'x')\np.write_text(s)\nPY",
    "python - <<'PY'\nimport pandas as pd\nfrom pathlib import Path\nINPUT = Path('input/demo')\nOUT = Path('output/eda')\npd.read_csv(INPUT / 'train.csv').describe().to_csv(OUT / 'd.csv')\nPY",
    "grep -rn 'kaggle competitions submit' docs/",
    "echo 'kaggle competitions submit demo -f s.csv -m x'",
    "git commit -m 'docs: kaggle competitions submit の手順を追記'",
    'git commit -m "fix: rm -rf input を防ぐ"',
    "git log --grep 'tools.submit --execute'",
    "find . -name '*.py' -exec grep -l foo {} +",
    "find input -type f -exec du -h {} +",
    "find input -name '*.csv' -exec ls -la {} \\;",
    "find . -type d -empty -delete",
    "find input -type d -empty -delete",
    "find . -name '*.pyc' | xargs rm -f",
    "find experiments -name '*.csv' -delete",
    "find . -maxdepth 1 -name '*.orig' -delete",
    "(cd input/demo && ls); rm -rf tmp_work",
    "pushd input/demo; ls; popd; rm -rf tmp_work",
    "cd /tmp/work && rm -rf input",
    "docker compose run --rm kaggle apt-get update",
    "docker compose run --rm kaggle bash",
    "kaggle competitions list -s submit",
    "kaggle config set -n competition -v demo",
    "pip install --upgrade kaggle",
    "conda create -n kaggle python=3.12",
    "perl -MList::Util=sum -e 'print sum(1,2)'",
    "perl -ne 'print if /a/' input/demo/train.csv",
    "make submit FILE=a.csv MSG='あとで --execute する'",
    "make -n submit-execute FILE=a.csv MSG=x",
    "make --dry-run push-kernel-execute",
    "python -c \"import pandas as pd; pd.read_csv('input/demo/train.csv').head().to_csv('/tmp/h.csv')\"",
    "python -c \"print(open('input/demo/train.csv').read().replace('a', 'b'))\"",
    "python -c \"print('kaggle competitions submit')\"",
    "python - <<'EOF'\nimport pandas as pd\nprint(pd.read_csv('input/demo/train.csv').shape)\nEOF",
    "cat <<EOF\nrm -rf input\nEOF",
    "cat > docs/note.md <<'EOF'\n提出は kaggle competitions submit で行う。rm -rf input はしない\nEOF",
    "python -m pytest tests/test_cv.py 2>&1 | tail -5",
    "awk -F, '{print $1}' input/demo/train.csv",
    "sort input/demo/train.csv | uniq -c | head",
    "gzip -k input/demo/train.csv",
    "gzip -c input/demo/train.csv > /tmp/train.csv.gz",
    "zstd input/demo/train.csv -o /tmp/t.zst",
    "tar czf /tmp/input.tgz input",
    "unzip input/demo.zip -d input/demo",
    "curl -fsSL https://example.com/x -o /tmp/x",
    "wget -q https://example.com/x -O /tmp/x",
    "cp -r input/demo /tmp/demo_copy",
    "rsync -a input/ /backup/input/",
    "git checkout -b feature/x",
    "git checkout main",
    "git stash",
    "git reset HEAD~1",
    "git reset -- utils/cv.py",
    "git -C /tmp/other status",
    "git -C /tmp/other checkout .",
    "ruff check tools/submit.py",
    "ls tools/submit.py && cat tools/submit.py | head",
    "which rm; type kaggle; man rm",
    "apt-get install -y make git",
    "time make test",
    "gh pr create --title x --body 'kaggle competitions submit の説明を直す'",
    "mkdir -p input/demo",
    "ls -la input/ | head; du -sh input",
    "for f in experiments/*/pipeline.py; do sed -i s/a/b/ $f; done",
    "echo x > /tmp/a.txt 2>&1",
    "python script.py --rm input",
    "FOO=$(date +%s); echo $FOO",
    "N=$(ls input | wc -l); echo $N",
    "export PYTHONPATH=$(pwd); python -m pytest -q",
    'rm -rf "$(mktemp -d)/x"',
    'cd "$(git rev-parse --show-toplevel)" && make test',
    "case $x in a) echo 1;; b) echo 2;; esac",
    "f() { echo hi; }; f",
    "if [ -f input/demo/train.csv ]; then echo ok; fi",
    "[ -d input ] || mkdir input",
    "test -f utils/cv.py && echo yes",
    "echo $((1+2))",
    "python -m tools.submit a.csv -m 'memo # not a comment'",
]


@pytest.mark.parametrize("command", ASK_INDIRECT + ASK_REVIEWED)
def test_commands_that_must_ask(project, command):
    assert ask(command, project), command


@pytest.mark.parametrize("command", PASS_INDIRECT + PASS_REVIEWED)
def test_commands_that_must_pass(project, command):
    assert ask(command, project) is None, command


# ---- 仕組みごとの確認 -------------------------------------------------------------------


def test_comments_and_heredoc_bodies_do_not_swallow_the_following_lines(project):
    # 再発防止: `#` のコメントやヒアドキュメントの本体にアポストロフィがあると、そこから先が
    # 「閉じていない引用符の中身」として読み飛ばされ、後ろの行のコマンドがすべて素通りしていた
    assert ask("ls  # don't forget\nrm -rf input", project)
    assert ask("cat <<EOF\nit's a note\nEOF\nrm -rf input", project)
    assert G.simple_commands("ls # don't\nrm -rf input") == [(["ls"], []), (["rm", "-rf", "input"], [])]
    assert G.simple_commands("echo a#b '#c' # d") == [(["echo", "a#b", "#c"], [])]  # 単語の途中の # はコメントではない
    # ヒアドキュメントの本体はデータ。シェルやインタプリタに渡したときだけ、コマンドやコードとして読む
    assert ask("cat <<EOF\nrm -rf input\nEOF", project) is None
    assert ask("bash <<EOF\nrm -rf input\nEOF", project)
    assert ask("cat <<-EOF | sh\n\trm -rf input\n\tEOF", project)
    assert ask("python - <<'PY'\nimport shutil\nshutil.rmtree('input')\nPY\necho done", project)
    # 閉じていない引用符があるときは、行ごとにも読む
    assert ask("echo \"it's\nrm -rf input", project)


def test_tokenizer_keeps_quotes_operators_and_redirections_apart():
    commands = G.simple_commands("echo 'a; rm -rf input' && cat x > out.txt 2>&1 | wc -l\nls")
    assert commands == [
        (["echo", "a; rm -rf input"], []),
        (["cat", "x"], ["out.txt"]),  # `2>&1` はファイル記述子の複製で、`1` というファイルへの書き込みではない
        (["wc", "-l"], []),
        (["ls"], []),
    ]
    assert G.simple_commands('echo "unterminated') == [(["echo", "unterminated"], [])]  # 例外を出さない
    assert G.simple_commands("a &> both.log; b >& other.log; c >&2; d 2>/dev/null") == [
        (["a"], ["both.log"]),
        (["b"], ["other.log"]),
        (["c"], []),
        (["d"], ["/dev/null"]),
    ]
    assert G.decide("echo 'kaggle datasets create は確認が入る'", root="/tmp/none") is None


def test_paths_are_checked_against_every_directory_the_shell_may_be_in(project):
    # 再発防止: `git -C /tmp status` や括弧の中の cd を「移動した」と覚えたままにして、後ろの
    # `rm -rf input` を別の場所の input として見逃していた。cd が失敗した場合の元の場所も候補に残す
    for command in (
        "git -C /tmp status && rm -rf input",
        "(cd /tmp && ls); rm -rf input",
        "cd /nonexistent; rm -rf input",
        "cd /tmp\nrm -rf input",
        "cd /tmp | cat; rm -rf input",
        "pushd /tmp; popd; rm -rf input",
    ):
        assert ask(command, project), command
    # `cd X && …` の続きは、X に移れたときしか実行されない。その間は X だけで判定する
    assert ask("cd /tmp/work && rm -rf input", project) is None
    assert ask("cd /tmp/work && rm -rf input; rm -rf input", project)
    # 括弧（サブシェル）や pushd/popd で戻ったあとは、元の場所だけで判定する（止めすぎない）
    assert ask("(cd input/demo && ls); rm -rf tmp_work", project) is None
    assert ask("pushd input/demo; ls; popd; rm -rf tmp_work", project) is None
    assert ask("cd input/demo; rm -rf tmp_work", project)
    # フックに渡された作業ディレクトリが input/ の中なら、相対パスはその中を指す
    inside = project / "input" / "demo"
    assert ask("rm train.csv", project, cwd=inside)
    assert ask("python -m pytest -q > /tmp/out.txt 2>&1", project, cwd=inside) is None
    assert ask("wget https://example.com/x.zip", project, cwd=inside)


def test_project_reached_through_a_symlink_is_still_protected(project, tmp_path):
    # 再発防止: プロジェクトの場所（CLAUDE_PROJECT_DIR）がリンクで、作業ディレクトリがリンク側のとき、
    # 実体のパスとしか比べていなかったので、まだ無いファイルへの書き込みや上位のフォルダの削除を見逃していた
    link = tmp_path / "proj_link"
    link.symlink_to(project, target_is_directory=True)
    for root, cwd in ((link, link), (project, link), (link, project)):
        for command in ("rm -rf .", "rm -rf input/not_yet.csv", "echo x > input/new.csv", "rm utils/cv.py"):
            assert ask(command, project, cwd=cwd, root=root), (command, root, cwd)
    assert ask(f"rm -rf {project}", project, cwd=link, root=link)
    assert ask(f"rm -rf {link}", project, cwd=project, root=project)
    assert ask("rm -rf output/experiments/x", project, cwd=link, root=link) is None


def test_unfrozen_projects_are_not_asked_about_the_evaluator(project):
    for command in (
        "git checkout .",
        "git reset --hard",
        "rm -rf competition/__pycache__",
        "find utils -name '*.py' -delete",
        "patch -p1 < x.diff",
        "sed -i s/a/b/ utils/cv.py",
        "cp -r /tmp/utils .",
    ):
        assert ask(command, project, frozen=[]) is None, command
    # 凍結の記録そのものは、凍結していなくても守る
    for command in (
        "rm competition/evaluator.lock.json",
        "echo x > competition/evaluator.lock.json",
        "git checkout -- competition/evaluator.lock.json",
    ):
        assert ask(command, project, frozen=[]), command


def test_glob_patterns_follow_shell_rules(project):
    # `*` は `/` をまたがない。ルートの `rm -f *.csv` は output/folds/ の fold 表には届かない
    assert G.glob_relations("/p/*.csv", "/p/output/folds/default.csv") == set()
    assert G.glob_relations("/p/o*", "/p/output/folds/default.csv") == {"above"}
    assert G.glob_relations("/p/utils/*.py", "/p/utils/cv.py") == {"same"}
    assert G.glob_relations("/p/*/demo", "/p/input") == {"inside"}
    assert "inside" in G.glob_relations("/p/**/*.csv", "/p/input")
    assert "same" in G.glob_relations("/p/**/*.csv", "/p/output/folds/default.csv")
    assert G.glob_relations("/q/*", "/p/input") == set()
    assert ask("rm -f *.csv *.log", project) is None
    assert ask("rm -rf */demo", project) and ask("rm -rf o*", project)


def test_one_unreadable_command_does_not_hide_the_rest(project, monkeypatch):
    # 再発防止: 解析の途中で例外が出ると（長すぎるファイル名など）、フック全体が「判定できない」で
    # 終わり、後ろに続く取り消せないコマンドまで素通りしていた
    assert ask("ls " + "a" * 5000 + "; rm -rf input", project)
    real = G._check_words

    def flaky(argv, *args, **kwargs):
        if argv[:1] == ["boom"]:
            raise RuntimeError("解析の失敗")
        return real(argv, *args, **kwargs)

    monkeypatch.setattr(G, "_check_words", flaky)
    assert ask("boom; rm -rf input", project)
    assert ask("boom", project) is None
    deep = "bash -c " * 40 + "true"
    assert ask(deep, project) is None  # 入れ子が深すぎても落ちない


def test_inline_python_is_judged_by_where_it_writes_not_by_what_it_reads(project):
    # 再発防止: 文字列に input/ が出てきて、どこかに書き込みの呼び出しがあるだけで止めていた
    # （input/ を読んで別の場所へ書く EDA のコードで毎回確認が出る）。一方で 'input'（末尾の / なし）を
    # 消すコードは見逃していた。書き込み先の式を、変数の代入を辿って判定する
    reads = "import pandas as pd\ndf = pd.read_csv('input/demo/train.csv')\nout = 'output/eda/x.csv'\ndf.to_csv(out)\n"
    assert ask(f"python - <<'PY'\n{reads}PY", project) is None
    writes = "from pathlib import Path\nINPUT = Path('input/demo')\n(INPUT / 'clean.csv').write_text('x')\n"
    assert ask(f"python - <<'PY'\n{writes}PY", project)
    assert ask("python -c \"import shutil; shutil.rmtree('input')\"", project)
    assert ask("python -c \"import os; [os.remove(p) for p in ['input/demo/train.csv']]\"", project)
    # 辿れない書き込み先（関数の引数など）があり、コードが評価器のパスを名指ししていれば確認する
    indirect = "from pathlib import Path\ndef put(path):\n    Path(path).write_text('x')\nput('utils/cv.py')\n"
    assert ask(f"python - <<'PY'\n{indirect}PY", project)
    # Python として読めないコード（シェルの変数が埋め込まれている）は、文字列の照合に切り替える
    assert ask("python -c \"open('input/demo/train.csv', 'w').write($X)\"", project)
    # 文字列の replace や表の rename は、ファイルの操作ではない
    harmless = "import pandas as pd\ns = open('input/demo/train.csv').read().replace('a', 'b')\nprint(len(s))\n"
    assert ask(f"python - <<'PY'\n{harmless}PY", project) is None


def test_random_input_never_raises_and_stays_fast(project):
    import random
    import string
    import time

    random.seed(0)
    alphabet = string.ascii_letters + string.digits + " \t\n'\"`$(){}[]<>|&;\\#*?!~=-/._,:%+@\x00"
    words = (
        "rm -rf input cd && || | ; $( ) ` ' \" <<EOF EOF \n python -c bash find . -exec {} \\; xargs git kaggle "
        "competitions submit > <( utils/cv.py for f in do done while read make ARGS=--execute sed -i * {a,b} $f # \\"
    ).split(" ")
    failures = []
    real = G._check_command

    def traced(*args, **kwargs):
        try:
            return real(*args, **kwargs)
        except Exception as exc:  # 握りつぶされる前に数える
            failures.append(repr(exc))
            raise

    G._check_command = traced
    try:
        started = time.time()
        for n in range(3000):
            if n % 2:
                text = "".join(random.choice(alphabet) for _ in range(random.randint(1, 120)))
            else:
                text = " ".join(random.choice(words) for _ in range(random.randint(1, 30)))
            ask(text, project)  # 例外が外に出ない
        elapsed = time.time() - started
    finally:
        G._check_command = real
    assert failures == []  # 途中で握りつぶした例外も無い
    assert elapsed < 30


# ---- 監査で見つかった抜け道（塞ぎ方の仕組みごと）---------------------------------------------
# 独立に作ったコマンド集での確認は tests/test_guard_bash_corpus.py。ここでは、仕組みの境目
# （止めるものと、よく似ていて止めないもの）を並べて確かめる。


@pytest.fixture(scope="module")
def guarded(tmp_path_factory):
    """フック・設定・提出台帳がそろったプロジェクト（評価器は凍結していない）。"""
    root = tmp_path_factory.mktemp("guarded")
    names = (
        ".claude/settings.json",
        ".claude/settings.local.json",
        ".claude/hooks/guard_bash.py",
        ".claude/skills/x/SKILL.md",
        "docs/submissions.csv",
        "docs/note.md",
        "input/demo/train.csv",
    )
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("x")
    return root


def check(commands, wanted, root, frozen=()):
    """commands の判定がすべて wanted（True なら確認を求める）かを確かめる。"""
    wrong = [command for command in commands if bool(ask(command, root, frozen=list(frozen))) != wanted]
    assert wrong == []


def test_substitutions_in_unquoted_heredocs_are_commands(project):
    # 再発防止: 区切りの単語を引用符で囲まないヒアドキュメントでは、本体の `$(…)` とバッククォートを
    # シェルが実行する。本体をすべてデータとして扱い、見逃していた
    submit = "kaggle competitions submit demo -f s.csv -m x"
    ran = [
        f"cat > docs/a.md <<EOF\n結果: $({submit})\nEOF",
        f"cat > docs/a.md <<EOF\n`{submit}`\nEOF",
        f"cat <<-EOF\n\tit's $({submit})\n\tEOF",
        f"cat <<EOF | tee x.md\n$({submit})\nEOF",
        f"cat <<A <<'B'\n$({submit})\nA\nplain\nB",
        "cat <<EOF\n$(rm -rf input)\nEOF",
        f'git commit -m "$(cat <<EOF\n`{submit}`\nEOF\n)"',
        f"cat <<EOF\nit's\nEOF\n{submit}",
    ]
    check(ran, True, project)
    data = [
        f"cat > docs/a.md <<'EOF'\n$({submit}) `{submit}`\nEOF",
        f'cat <<"EOF"\n$({submit})\nEOF',
        f"cat <<\\EOF\n$({submit})\nEOF",
        f"cat <<EOF\n\\$({submit}) \\`{submit}\\`\nEOF",
        f"cat <<EOF\n{submit}\n$(date) $((1 + 2)) ${{HOME}}\nEOF",
    ]
    check(data, False, project)


def test_apostrophes_in_a_commit_message_heredoc_are_not_open_quotes(project):
    # 再発防止: `$(cat <<'EOF' … EOF)` の本体にアポストロフィがあると、引用符が閉じていないと誤解し、
    # 本文の説明を提出コマンドとして止めていた。逆に、その後ろに続くコマンドは見逃していた
    message = "git commit -m \"$(cat <<'EOF'\nfix: don't stop here\n\n`kaggle competitions submit` の説明\nEOF\n)\""
    assert ask(message, project) is None
    assert ask(message + " && kaggle competitions submit demo -f s.csv -m x", project)
    assert ask(message + " && git push", project) is None
    assert ask(message.replace("EOF\n)", "EOF)") + " && git push", project) is None


KAGGLE_READS = [
    "kaggle competitions list -s submit",
    "kaggle competitions topics list demo",
    "kaggle competitions topic-messages demo 1",
    "kaggle competitions team-submissions demo",
    "kaggle competitions submission-download 1",
    "kaggle competitions pages demo",  # pages <コンペ名> は pages list の省略形
    "kaggle competitions pages list demo --content",
    "kaggle competitions settings get demo",
    "kaggle competitions solution status demo",
    "kaggle c leaderboard demo --show",
    "kaggle d status me/x",
    "kaggle k get me/x -p /tmp/k",
    "kaggle m i v download a/b/c/d/1",
    "kaggle models variations list a/b",
    "kaggle benchmarks tasks list",
    "kaggle b t status x",
    "kaggle forums topics list",
    "kaggle f topics show 1",
    "kaggle config set -n competition -v demo",
    "kaggle auth login",
    "kaggle quota",
    "kaggle search lightgbm",
    "kaggle -W --debug datasets files me/x",
    "kaggle --version",
    "kaggle --help",
    "kaggle competitions",
    "kaggle datasets frobnicate --help",
    "SUB=files; kaggle competitions $SUB demo",
    "ls | xargs -I{} kaggle datasets files {}",
]
KAGGLE_WRITES = [
    "kaggle competitions frobnicate demo",  # 一覧に無い動詞は、読むだけと分からないので確認する
    "kaggle competitions $ACTION demo -f s.csv",
    'kaggle competitions "${ACTION:-list}" demo',
    "kaggle datasets $(cat verb.txt) -p x",
    'kaggle "$GROUP" submit demo',
    "kaggle discussions post demo",  # 知らない種類のコマンド
    "echo submit | xargs kaggle competitions",
    "kaggle competitions pages update demo rules",
    "kaggle competitions settings update demo",
    "kaggle competitions data update demo",
    "kaggle competitions launch demo",
    "kaggle competitions host-add demo me",
    "kaggle datasets metadata --upd -p x me/x",  # argparse はオプション名の省略を受け付ける
    "kaggle m i v create me/x/pyTorch/base -p x",
    "kaggle models variations versions delete me/x/pyTorch/base/1",
    "kaggle benchmarks tasks run x",
    "kaggle b t publish x",
    "kaggle files u x.bin",
    "kaggle auth revoke",
    "kaggle " + "--debug " * 20 + "competitions submit demo -f s.csv",
    "function push { kaggle kernels push -p kernel; }",
    "python -m kaggle competitions $ACTION demo",
    "python -m kaggle discussions post demo",
    "python -c \"import os; os.system(f'kaggle competitions {verb} demo')\"",
]


def test_kaggle_verbs_ask_unless_known_to_be_read_only(project):
    check(KAGGLE_READS, False, project)
    check(KAGGLE_WRITES, True, project)
    # 理由の文言は、分かっている書き込みと、判断できないもので分ける
    assert ask("kaggle c submit demo -f x", project) == G.MSG_SUBMIT
    assert ask("kaggle kernels push", project) == G.MSG_UPLOAD
    assert ask("kaggle competitions frobnicate", project) == G.MSG_KAGGLE_UNKNOWN


def test_commands_named_indirectly_are_recognised(project):
    check(
        [
            "$KAGGLE_BIN competitions submit demo -f s.csv -m x",
            '"$BIN" kernels push',
            "$K c $ACTION demo",
            "sudo $KAGGLE_BIN datasets create -p x",
            "${KAGGLE:-kaggle} datasets version -p x -m u",
            "$(which kaggle) competitions submit demo -f s.csv -m x",
            "$(command -v kaggle) datasets frobnicate",
            "`which kaggle` kernels push",
            "$(which -a python3 | head -1) -m tools.submit a.csv -m x --execute",
            "${MAKE:-make} submit-execute FILE=a",
            "${RM:-rm} -rf input",
            "alias kg=.venv/bin/kaggle\nkg competitions submit demo -f s.csv -m x",
        ],
        True,
        project,
    )
    check(
        [
            "$KAGGLE_BIN competitions list",
            "$(which kaggle) kernels status me/k",
            "${KAGGLE:-kaggle} datasets files me/x",
            '"$PYTHON" train.py --config c.yaml',
            "$RUNNER models train.py",
            "${PYTHON:-python} -m pytest -q",
            "echo $KAGGLE_BIN competitions submit",
            "alias kg=kaggle\nkg competitions list",
            "$(which python3) --version",
        ],
        False,
        project,
    )


def test_unknown_wrappers_are_scanned_for_sends(project):
    # 知らないコマンドの引数に、送信のコマンドがそのまま、または引用符で包んで渡されている
    check(
        [
            "docker run --rm gcr.io/kaggle-images/python kaggle competitions submit demo -f s.csv -m x",
            "docker run --rm gcr.io/kaggle-images/python bash -c 'kaggle kernels push'",
            "docker run --rm gcr.io/kaggle-images/python python -m tools.submit a.csv -m x --execute",
            "docker run --name test img kaggle datasets create -p x",
            "docker exec test kaggle datasets create -p x",
            "conda run -n test kaggle competitions submit demo -f s.csv -m x",
            "tmux new-session -d -s test 'kaggle datasets version -p x -m u'",
            "tmux new-window 'python tools/push_kaggle.py kernel --execute'",
            "somewrapper --cmd='kaggle kernels delete me/k'",
            "somewrapper 'make upload-model-execute DIR=x'",
            "somewrapper 'make submit ARGS=--execute'",
            "somewrapper 'python -m tools.evaluator_lock refreeze --reason x'",
            "somewrapper 'python -m kaggle.cli competitions submit demo'",
            "somewrapper \"python -c 'import kaggle; kaggle.api.dataset_create_new(1)'\"",
            "somewrapper 'hf upload me/x model.bin'",
            "somewrapper 'kaggle competitions $ACTION demo'",
            "somewrapper 'echo \"kaggle competitions submit demo -f s.csv\" | bash'",
            "somewrapper 'python -mtools.submit a.csv -m x --execute'",
            "somewrapper '$(which kaggle) kernels push'",
            "ssh host 'echo \"cd x; kaggle c submit demo -m $(date)\" | bash'",
            "ssh host 'echo \"kaggle c submit demo -f x\" > run.sh; bash run.sh'",
            "ssh host <<'EOF'\ncd work\nkaggle competitions submit demo -f s.csv -m x\nEOF",
            "echo 'kaggle competitions submit demo -f s.csv' | ssh -p 22 me@host",
            "echo 'kaggle competitions submit demo -f s.csv' | at 09:01",
            "echo 'kaggle kernels push' | sudo batch",
            "echo '0 9 * * * kaggle competitions submit demo -f s.csv' | crontab -",
            "at 09:01 <<< 'rm -rf input'",
        ],
        True,
        project,
    )
    check(
        [
            "docker run --rm gcr.io/kaggle-images/python kaggle competitions list",
            "docker run --rm gcr.io/kaggle-images/python python train.py",
            "docker compose run --rm kaggle python train.py --notes 'kaggle competitions submit の前'",
            "uv run python train.py --notes 'after this, kaggle competitions submit'",
            "uv run pytest -q -k 'kaggle datasets create'",
            "pkill -f 'kaggle datasets version'",
            "ssh host 'grep -rn \"kaggle kernels push\" work | head'",
            "ssh host 'echo \"kaggle kernels push\"; ls'",
            "ssh host 'git commit -m \"kaggle kernels push の説明\"'",
            "ssh host 'echo \"kaggle kernels push\"; bash train.sh > log.txt'",
            "ssh host 'rm -rf input'",  # ssh 先のパスは追わない
            "ssh host <<'EOF'\nrm -rf input\nEOF",
            "tmux new-session -d 'kaggle competitions leaderboard demo'",
            "somewrapper 'the kaggle competitions page, and make a plan'",
            "somewrapper 'python -m tools.submit a.csv -m x'",
            "echo 'kaggle competitions submit demo' | wc -c",
            "echo 'kaggle competitions submit demo' | pbcopy",
            "cat notes.md | ssh host 'cat > notes.md'",
        ],
        False,
        project,
    )


def test_commands_after_an_unread_script_are_still_looked_at(project):
    # 再発防止: `bash tools/run_bg.sh start x -- kaggle …` を「中身の分からないスクリプト = 問題なし」と
    # 判定し、後ろの単語を見ていなかった。run_bg.sh は、このリポジトリで長いコマンドを流すときの正規の書き方
    submit = "kaggle competitions submit demo -f s.csv -m x"
    background = "tools/run_bg.sh start x --"
    check(
        [
            f"bash {background} {submit}",
            f"bash {background} python -m tools.submit a.csv -m x --execute",
            f"bash {background} make submit-execute FILE=a.csv MSG=x",
            f"bash {background} bash -c '{submit}'",
            f"bash {background} rm -rf input",
            f"sh -x ./{background} {submit}",
            f"{background} {submit}",
            "tools/run_bg.sh start test -- rm -rf input",  # ジョブ名が、読むだけのコマンドと同じ
            f"python wrapper.py -- {submit}",
            f"python3 -m wrapper -- {submit}",
            f"uv run python wrapper.py {submit}",
            f"bash wrapper.sh {submit}",
            f"bash wrapper.sh '{submit}'",
            f"node wrapper.js -- {submit}",
            # -c は、スクリプト名より前にあるときだけシェルの指定
            f"bash -ec '{submit}'",
            f"bash -ce '{submit}'",
            f"bash -c -e '{submit}'",
            f"bash --norc -o pipefail -c '{submit}'",
        ],
        True,
        project,
    )
    check(
        [
            "bash scripts/submit.sh output/exp001/submission.csv",
            f"bash {background} python -m experiments.exp001_x.run exp=001",
            f"bash {background} grep -rn '{submit}' docs",
            "bash tools/run_bg.sh status",
            "bash tools/run_bg.sh tail submit",
            "bash train.sh -c configs/exp001.yaml -s 1",
            "bash -n scripts/submit.sh",
            f"python train.py --notes '{submit} の前'",  # スクリプトへの引数の文章
            f"python -m experiments.exp001_x.run exp.notes='{submit} の前'",
            "python -m pytest -q -k submit",
        ],
        False,
        project,
    )


def test_run_bg_command_starts_where_run_bg_itself_starts_it(project):
    # 再発防止: 最初の `--` までを読み飛ばしていたので、ジョブ名の直後の `--` を省き、コマンド自身が `--` を
    # 含むと、実行される本体を見ていなかった。tools/run_bg.sh は、ジョブ名の直後の `--` だけを外す
    for prefix in ("tools/run_bg.sh start x", "tools/run_bg.sh start x --", "bash tools/run_bg.sh start test"):
        check(
            [
                f"{prefix} python -m tools.submit -m x --execute -- a.csv",
                f"{prefix} rm -rf -- input",
                f"{prefix} rm -rf input",
                f"{prefix} kaggle competitions submit demo -f s.csv -m x",
            ],
            True,
            project,
        )
        check(
            [
                f"{prefix} python -m tools.submit -m x -- a.csv",
                f"{prefix} rm -rf -- output/tmp",
                f"{prefix} grep -rn -- 'kaggle kernels push' docs",
                f"{prefix} python -m experiments.exp001_x.run exp=001",
            ],
            False,
            project,
        )
    check(["tools/run_bg.sh start x", "tools/run_bg.sh start", "tools/run_bg.sh start x --"], False, project)


def test_commands_given_to_su_and_script_are_read_in_every_spelling(guarded):
    # 再発防止: `-c` との完全一致だけを探すように変えて、`script -qc '…'` や `su user -lc '…'` の中身を
    # 調べなくなっていた。最後の粗い照合は送信のコマンドしか探さないので、削除と書き換えが素通りした
    (guarded / "output").mkdir(exist_ok=True)
    (guarded / "output/autoloop.json").write_text("{}")
    spellings = [
        "script -c {} /dev/null",
        "script -q -c {} /dev/null",
        "script -qc {} /dev/null",
        "script -qec {} /dev/null",
        "script -qc{} /dev/null",
        "script /dev/null -qc {}",
        "script -O c.log -qc {}",
        "script -Oc.log -qc {}",
        "script --command {} /dev/null",
        "script --command={} /dev/null",
        "su user -c {}",
        "su user -lc {}",
        "su - user -s /bin/bash -c {}",
        "su -lc {} user",
        "su --session-command={} user",
        "runuser -u user -lc {}",
        "sudo script -qc {} /dev/null",
        "flock /tmp/lock -c {}",
    ]
    for inner, reason in (
        ("rm -rf input", G.MSG_INPUT),
        ("rm output/autoloop.json", G.MSG_LOOP),
        ("rm docs/submissions.csv", G.MSG_LEDGER),
        ("echo x >> utils/cv.py", G.msg_kept("utils/cv.py")),
        ("kaggle competitions submit demo -f s.csv", G.MSG_SUBMIT),
        ("rm -rf output/tmp && ls input", None),
        ("kaggle competitions list", None),
    ):
        for spelling in spellings:
            command = spelling.format(f"'{inner}'")
            assert ask(command, guarded, frozen=["utils/cv.py"]) == reason, command


def test_options_of_a_watched_command_are_kept(project):
    # 再発防止: watch のオプションと一緒に、中のコマンドのオプション（--execute や -m）まで捨てていた
    check(
        [
            "watch -n 3600 python -m tools.submit a.csv -m x --execute",
            "watch -n3600 -d python tools/submit.py a.csv -m x --execute",
            "watch --interval=60 kaggle datasets metadata me/x --update -p x",
            "watch -n 60 'kaggle kernels push'",
            "watch rm -rf input",
            "watch -n 5 bash -c 'kaggle kernels push'",  # -x なら、引数の区切りがそのまま渡る
            "watch -x bash -c 'rm -rf input'",
            "watch -n 5 'kaggle kernels' push",  # 既定では、空白でつないでシェルに渡る
            'watch -n 5 rm -rf "$(pwd)/input"',
        ],
        True,
        project,
    )
    check(
        [
            "watch -n 60 python -m tools.submit a.csv -m x",
            "watch -n 60 'kaggle competitions submissions demo | head -4'",
            "watch nvidia-smi",
            "watch -n 5 grep -rn 'kaggle kernels push' docs",
            "watch -n 5 kaggle datasets create -h",
            "npm run watch",
            "watch",
        ],
        False,
        project,
    )


def test_kaggle_as_a_package_name_is_not_a_command(project):
    # 再発防止: パッケージ名の並び（`uv add kaggle datasets …`）を kaggle CLI の未知の動詞とみなして止めていた
    check(
        [
            "uv add kaggle datasets transformers",
            "uv pip install kaggle datasets transformers",
            "python -m pip install kaggle datasets transformers",
            "conda install -c conda-forge kaggle datasets pandas",
        ],
        False,
        project,
    )
    check(
        [
            "uv run kaggle datasets frobnicate",
            "uv add kaggle && uv run kaggle datasets frobnicate",
            "uv add kaggle datasets && kaggle datasets create -p x",
        ],
        True,
        project,
    )


def test_analysis_cut_off_by_depth_falls_back_to_the_coarse_scan(project):
    def nested(command, times):
        for _ in range(times):
            command = "bash -c '" + command.replace("'", "'\\''") + "'"
        return command

    submit = "kaggle competitions submit demo -f s.csv -m x"
    for times in (1, 4, 6, 9):
        assert ask(nested(submit, times), project), times
        assert ask("echo " + "$(echo " * times + f"$({submit})" + ")" * times, project), times
        assert ask(nested("ls -la", times), project) is None, times
        assert ask(nested("kaggle competitions list", times), project) is None, times


def test_scripts_written_in_the_same_command_are_read_however_they_are_started(project):
    # 再発防止: `bash run.sh` では中身を見ていたが、`./run.sh` と `source run.sh` では見ていなかった
    write = "cat > run.sh <<'EOF'\nkaggle competitions submit demo -f s.csv -m x\nEOF\n"
    api = "cat > up.py <<'EOF'\n#!/usr/bin/env python\nimport kagglehub\nkagglehub.model_upload('a', 'b')\nEOF\n"
    check(
        [write + "chmod +x run.sh && ./run.sh", write + "source run.sh", write + ". ./run.sh", api + "./up.py"],
        True,
        project,
    )
    check([write + "chmod +x run.sh", write + "cat run.sh", write + "./other.sh"], False, project)


def test_unbalanced_quotes_do_not_hide_a_send(project):
    assert ask('echo "ready; kaggle competitions submit demo -f s.csv', project)
    assert ask('echo "ready; ls', project) is None


def run(stdin: bytes, root):
    """フックとして起動し、確認を求めたか（True / False）を返す。例外で終わったら失敗にする。"""
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root)}
    done = subprocess.run([sys.executable, str(HOOK)], input=stdin, capture_output=True, env=env, timeout=60)
    assert done.returncode == 0, done.stderr
    if not done.stdout.strip():
        return False
    return json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_unreadable_payloads_are_scanned_instead_of_ignored(project):
    submit = "kaggle competitions submit demo -f s.csv -m x"
    harmful = [
        b'{"tool_input": {"command": "echo \xff\xfe; ' + submit.encode() + b'"}}',  # UTF-8 として読めない
        json.dumps({"tool_input": submit}).encode(),
        json.dumps({"tool_input": {"command": submit.split()}}).encode(),
        json.dumps({"tool_input": {"command": ["bash", "-c", f"cd x\n{submit}"]}}).encode(),
        json.dumps([{"command": submit}]).encode(),
        json.dumps({"tool_input": {"command": submit}}).encode()[:-2],  # 途中で切れた JSON
        b"\xef\xbb\xbf" + json.dumps({"tool_input": {"command": submit}}).encode(),
        json.dumps({"tool_input": {"command": submit}, "cwd": 3}).encode(),
        b"[" * 200000 + submit.encode(),
        json.dumps(
            {"tool_input": {"cmd": submit}}
        ).encode(),  # コマンドが別のキーに入っている（入力の形が変わった場合）
        json.dumps({"tool_input": {"command": "", "script": submit}}).encode(),
    ]
    for stdin in harmful:
        assert run(stdin, project), stdin[:80]
    harmless = [
        b"",
        b"not json",
        b'{"tool_input": {"command": "echo \xff\xfe"}}',
        json.dumps({"tool_input": "ls"}).encode(),
        json.dumps({"tool_input": {"command": ["kaggle", "competitions", "list"]}}).encode(),
        json.dumps({"tool_input": {"command": None}}).encode(),
        json.dumps({"tool_input": {}}).encode(),
        b"null",
    ]
    for stdin in harmless:
        assert not run(stdin, project), stdin[:80]


def test_a_crash_while_reading_a_command_falls_back_to_the_scan(project, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("解析の失敗")

    monkeypatch.setattr(G, "_check_words", broken)
    assert ask("kaggle competitions submit demo -f s.csv", project)
    assert ask("ls -la", project) is None


def test_long_inputs_are_judged_in_time(project):
    # 再発防止: 粗い照合の正規表現が文字数の2乗以上の時間を使い、フックが時間切れになると
    # コマンドがそのまま実行されていた
    slow = [
        "mytool '" + "kaggle c " * 3000 + "'",
        "mytool '" + "kaggle c " * 30000 + "submit'",
        "mytool " + "kaggle x " * 20000,
        "mytool '" + "tools/submit " * 20000 + "'",
        'python -c "' + "tools.submit " * 20000 + '"',
        "mytool '" + "competition_submit " * 20000 + "'",
        "mytool '" + "$(" * 20000 + "'",
        "echo " + "$(" * 20000,
        "cat <<EOF\n" + "$(a) `b` " * 5000 + "\nEOF",
        "a" * 300000,
    ]
    for command in slow:
        started = time.process_time()  # ほかの処理で混んでいても変わらないよう、使った CPU 時間で測る
        ask(command, project)
        assert time.process_time() - started < 3, command[:60]


def test_the_hook_stops_analysing_before_its_own_timeout(project):
    # どこかの解析が長引いても、フックの時間切れ（.claude/settings.json の timeout）より前に粗い照合へ切り替える
    slow = "import time\nimport importlib.util\n" + (
        f"spec = importlib.util.spec_from_file_location('g', {str(HOOK)!r})\n"
        "g = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(g)\n"
        "g.TIME_LIMIT = 0.5\ng._check_words = lambda *a, **k: time.sleep(30)\nraise SystemExit(g.main())\n"
    )
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project)}
    for command, wanted in (("kaggle c submit demo -f x", True), ("ls", False)):
        payload = json.dumps({"tool_input": {"command": command}})
        done = subprocess.run(
            [sys.executable, "-c", slow], input=payload, capture_output=True, text=True, env=env, timeout=20
        )
        assert done.returncode == 0 and bool(done.stdout.strip()) == wanted, (command, done.stderr)
    settings = json.loads((ROOT / ".claude/settings.json").read_text())
    limits = [h.get("timeout", 600) for g in settings["hooks"]["PreToolUse"] for h in g["hooks"]]
    assert min(limits) > G.TIME_LIMIT


def test_guardrails_and_the_ledger_are_protected_from_the_shell(guarded):
    # 編集ツールでの変更は protect_paths.py が確認する。同じ変更をシェルから行ったときも確認する
    guardrail = [
        "rm .claude/hooks/guard_bash.py",
        "rm -rf .claude",
        "sed -i '' 's/ask/allow/' .claude/settings.json",
        "echo '{}' > .claude/settings.local.json",
        "echo 'x' >> .claude/hooks/new_hook.py",
        "mv .claude/settings.json /tmp/x",
        "mv .claude/hooks .claude/hooks.off",
        "cp /tmp/settings.json .claude/",
        "chmod 000 .claude/hooks/guard_bash.py",
        "chmod -R a-x .claude",
        "cd .claude && rm settings.json",
        "find .claude -name '*.py' -delete",
        "find .claude/hooks -type f | xargs rm",
        "git checkout origin/main -- .claude/",
        "git restore --source=HEAD~3 .claude/settings.json",
        "git rm .claude/settings.json",
        "python -c \"open('.claude/settings.json', 'w').write('{}')\"",
        "node -e \"require('fs').writeFileSync('.claude/settings.json', '{}')\"",
        'rm "$(git rev-parse --show-toplevel)/.claude/settings.json"',
        "ln -sf /tmp/x .claude/settings.json",
        "jq '.hooks = {}' .claude/settings.json | sponge .claude/settings.json",
    ]
    ledger = [
        "rm docs/submissions.csv",
        "rm -rf docs",
        "head -1 docs/submissions.csv > /tmp/x && mv /tmp/x docs/submissions.csv",
        "echo '2027-01-01,x' >> docs/submissions.csv",
        "git checkout -- docs/submissions.csv",
        "find docs -name '*.csv' -delete",
        "python -c \"import pandas as pd; pd.DataFrame().to_csv('docs/submissions.csv')\"",
    ]
    for command in guardrail:
        assert ask(command, guarded, frozen=[]) == G.MSG_GUARDRAIL, command
    for command in ledger:
        assert ask(command, guarded, frozen=[]) == G.MSG_LEDGER, command
    check(
        [
            "cat .claude/settings.json docs/submissions.csv",
            "cp docs/submissions.csv /tmp/x.csv",
            "cp -r .claude /tmp/claude_backup",
            "git add .claude/settings.json docs/submissions.csv",
            "git diff -- .claude/hooks",
            "git restore --staged .claude/settings.json",
            "git rm --cached .claude/settings.local.json",
            "git checkout .",
            "rm -rf .claude/skills/x",
            "echo x > .claude/skills/x/SKILL.md",
            "chmod +x tools/run_bg.sh",
            "echo memo >> docs/note.md",
            "find docs -name '*.md' | xargs sed -i s/a/b/",
            "python -m tools.submit a.csv -m x",
            "python -m tools.check_submission",
            "make lb",
            "python -m pytest tests/test_hooks.py",
            "python .claude/hooks/guard_bash.py < payload.json",
            "python -c \"import json; d = json.load(open('.claude/settings.json')); json.dump(d, open('/tmp/x', 'w'))\"",
            "python - <<'PY'\nimport pandas as pd\nd = pd.read_csv('docs/submissions.csv')\nd.to_csv(OUT)\nPY",
        ],
        False,
        guarded,
    )


def test_shell_and_edit_tools_protect_the_same_places(tmp_path):
    # 片方の一覧にだけ足すと、もう片方の経路から同じファイルを書き換えられる
    spec = importlib.util.spec_from_file_location("protect_paths", HOOK.with_name("protect_paths.py"))
    protect = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(protect)
    # utils/evaluator.py は、凍結前はシェルから変えてよい（凍結すると、評価器の一覧に入って守られる）
    assert set(G.GUARDED) == (set(protect.ASK_FILES) - {"utils/evaluator.py"}) | {G.HOOKS_DIR}
    for rel in G.GUARDED:
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
        assert ask(f"rm -rf {rel}", tmp_path, frozen=[]) == G.GUARDED[rel], rel
        assert ask(f"echo x > {rel}", tmp_path, frozen=[]) == G.GUARDED[rel], rel
        assert ask(f"cat {rel} && git add {rel}", tmp_path, frozen=[]) is None, rel
    assert ask("sed -i '' 's/--execute/--dry-run/' tools/submit.py", tmp_path, frozen=[])
    assert ask("python tools/submit.py a.csv -m x && make submit FILE=a MSG=b", tmp_path, frozen=[]) is None


@pytest.mark.parametrize("rel", ["utils/competition.py", "utils/cv.py"])
def test_a_frozen_file_is_treated_as_the_evaluator_even_if_it_is_guarded_before_the_freeze(project, rel):
    # utils/competition.py は凍結の前から確認する。凍結したあとの扱いが、ほかの評価器より緩くならないようにする
    (project / "utils/competition.py").write_text("x")
    names_it = f"python - <<'PY'\nimport sys\ntext = open('{rel}').read()\nopen(sys.argv[1], 'w').write(text)\nPY"
    frozen = [*FROZEN, "utils/competition.py"]
    for command in (f"echo x >> {rel}", f"git checkout HEAD~3 -- {rel}", names_it):
        assert "凍結中の評価器" in (ask(command, project, frozen=frozen) or ""), command
    assert ask(f"cat {rel}", project, frozen=frozen) is None
    assert ask(names_it, project, frozen=[]) is None  # 凍結の前は、読むだけのことも多いので通す


def test_letter_case_is_ignored_only_where_the_filesystem_ignores_it(guarded, monkeypatch):
    # 再発防止: macOS の既定のファイルシステムでは `Input/a.csv` は input/a.csv と同じファイルだが、文字列の
    # 違いだけで別の場所とみなしていた。区別する環境（多くの Linux）では、別の場所のまま扱う
    (guarded / "case_probe").write_text("x")
    ignores_case = (guarded / "CASE_PROBE").exists()
    frozen = ["utils/cv.py"]  # まだ無いファイルでも、名前で比べる
    other_case = [
        ("rm Input/a.csv", G.MSG_INPUT),
        ("echo x > Input/a.csv", G.MSG_INPUT),
        ("rm INPUT/demo/*.csv", G.MSG_INPUT),
        ("cd Input && rm new.csv", G.MSG_INPUT),
        ('rm "$DIR/Input/a.csv"', G.MSG_INPUT),
        ("find Input/new -delete", G.MSG_INPUT),
        ("find . -path './Input/*' -delete", None),  # find の -path は文字列の照合で、大文字小文字を区別する
        ("python -c \"open('Input/a.csv', 'w').write('x')\"", G.MSG_INPUT),
        ("echo x >> Utils/CV.py", G.msg_kept("utils/cv.py")),
        ("rm -rf .Claude", G.MSG_GUARDRAIL),
        ("echo x > .claude/Hooks/new.py", G.MSG_GUARDRAIL),
        ("rm .CLAUDE/hooks/*", G.MSG_GUARDRAIL),
        ("echo x >> Docs/Submissions.csv", G.MSG_LEDGER),
        ("echo '{}' > output/AutoLoop.json", G.MSG_LOOP),
        ("sed -i s/a/b/ makefile", G.MSG_ENFORCER),
        ("python Tools/Submit.py a.csv -m x --execute", G.MSG_SUBMIT),
        ("find .Claude -path '*/hooks/*' -delete", G.MSG_GUARDRAIL),
        ("rm -rf I*", None),  # シェルの glob は、名前を大文字小文字を区別して選ぶ
        ("rm Inputs/a.csv", None),
        ("cat Input/a.csv", None),
    ]
    for command, reason in other_case:
        assert ask(command, guarded, frozen=frozen) == (reason if ignores_case else None), command
    # どちらの環境で走らせても、区別しない側の判定を確かめる
    monkeypatch.setattr(G, "_ignores_case", lambda root: True)
    for command, reason in other_case:
        assert ask(command, guarded, frozen=frozen) == reason, command


def test_case_sensitivity_is_measured_from_the_project_itself(tmp_path):
    assert G._ignores_case(str(tmp_path)) is False  # 空のフォルダと、無いフォルダでは調べようがない
    assert G._ignores_case(str(tmp_path / "missing")) is False
    (tmp_path / "123").write_text("x")  # 大文字小文字の無い名前と、リンク先の無いリンクしか無くても調べられる
    (tmp_path / "broken").symlink_to(tmp_path / "nowhere")
    assert G._ignores_case(str(tmp_path)) == os.path.lexists(tmp_path / "BROKEN")


def test_only_a_person_ends_the_autonomous_loop(tmp_path):
    # ループ中は、試行数・時間の上限と、送信を断る仕組みが働く。エージェントが自分でループを終えたり、記録を
    # 消したりすると、どちらも外れる
    for name in ("output/autoloop.json", "output/experiments/exp001/001/results.json", "tools/loop_guard.py"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("{}")
    ends = [
        "make loop-stop",
        "make RUNNER= loop-stop",
        "make results && make loop-stop",
        "python -m tools.loop_guard stop",
        "python3 -m tools.loop_guard stop",
        "uv run python -m tools.loop_guard stop",
        "python tools/loop_guard.py stop",
        "uv run python3 tools/loop_guard.py stop",
        "cd tools && python loop_guard.py stop",
        "bash -c 'make loop-stop'",
        "somewrapper 'python -m tools.loop_guard stop'",
        "python -c \"from tools.loop_guard import cli; cli(['stop'])\"",
        'python -c "from tools import loop_guard; loop_guard.stop.callback()"',
        "rm output/autoloop.json",
        "rm -f output/*.json",
        "rm -rf output",
        "mv output/autoloop.json /tmp/x",
        "mv output output_old",
        "echo '{}' > output/autoloop.json",
        "sed -i 's/20/200/' output/autoloop.json",
        "cp /tmp/x output/autoloop.json",
        "find output -name '*.json' -delete",
        "cd output && rm autoloop.json",
        "python -c \"from pathlib import Path; Path('output/autoloop.json').unlink()\"",
    ]
    for command in ends:
        assert ask(command, tmp_path, frozen=[]) == G.MSG_LOOP, command
    assert "人が" in G.MSG_LOOP
    check(
        [
            "make loop-start",
            "make loop-status",
            "make -n loop-stop",
            "make train EXP=exp001 NUM=002",
            "python -m tools.loop_guard start",
            "python -m tools.loop_guard check",
            "uv run python -m tools.loop_guard status",
            "python tools/loop_guard.py status",
            "cat output/autoloop.json",
            "cp output/autoloop.json /tmp/x",
            "grep -rn 'make loop-stop' docs",
            "git commit -m 'docs: make loop-stop は人が実行する'",
            "rm -rf output/experiments/exp001/001",
            "python -m pytest tests/test_loop_guard.py",
        ],
        False,
        tmp_path,
    )
    # ループの外では、記録は無い。ほかの JSON を消す操作まで止めない
    (tmp_path / "output/autoloop.json").unlink()
    check(["rm -f output/*.json", "rm -rf output", "find output -name '*.json' -delete"], False, tmp_path)
    assert ask("echo '{}' > output/autoloop.json", tmp_path, frozen=[]) == G.MSG_LOOP


def test_the_human_override_and_unguarded_agents_ask(project):
    override = [
        "KAGGLE_ALLOW_EVALUATOR_EDIT=1 claude -p 'edit the metric'",
        "export KAGGLE_ALLOW_EVALUATOR_EDIT=1",
        "KAGGLE_ALLOW_EVALUATOR_EDIT=1; export KAGGLE_ALLOW_EVALUATOR_EDIT; claude",
        "env KAGGLE_ALLOW_EVALUATOR_EDIT=1 claude -p x",
        "bash -c 'KAGGLE_ALLOW_EVALUATOR_EDIT=1 python x.py'",
        "tmux new-session 'KAGGLE_ALLOW_EVALUATOR_EDIT=1 claude'",
    ]
    for command in override:
        assert ask(command, project) == G.MSG_OVERRIDE, command
    agents = [
        "claude -p --dangerously-skip-permissions 'fix it'",
        "claude --allow-dangerously-skip-permissions",
        "claude --permission-mode bypassPermissions -p x",
        "claude --permission-mode=bypassPermissions -p x",
        "claude -p --setting-sources user 'fix it'",  # プロジェクトの設定を読まないので、このフックも外れる
        "claude --bare -p x",
        "npx -y @anthropic-ai/claude-code --dangerously-skip-permissions",
        "codex exec --dangerously-bypass-approvals-and-sandbox 'fix it'",
        "codex --yolo",
        "codex exec -s danger-full-access x",
        "codex exec --sandbox=danger-full-access x",
        "codex exec -c 'sandbox_mode = \"danger-full-access\"' x",
        "tmux new-session -d 'claude --dangerously-skip-permissions'",
        "timeout 600 claude -p --dangerously-skip-permissions x",
    ]
    for command in agents:
        assert ask(command, project) == G.MSG_AGENT, command
    check(
        [
            "echo KAGGLE_ALLOW_EVALUATOR_EDIT=1",
            "grep -rn 'KAGGLE_ALLOW_EVALUATOR_EDIT=1' docs",
            "KAGGLE_ALLOW_EVALUATOR_EDIT= python -m pytest -q",
            "claude -p 'review the diff'",
            "claude -p --model opus --disallowed-tools 'Bash Edit Write NotebookEdit' --no-session-persistence",
            "claude -p --setting-sources project,local x",
            "claude -p 'never use --dangerously-skip-permissions here'",
            "codex exec -s read-only -m gpt-x -c 'model_reasoning_effort=\"xhigh\"' -",
            "claude -p 'kaggle datasets version を呼ぶ箇所を確認して'",
            "cat prompt.md | codex exec -s read-only -",
            "claude mcp list",
        ],
        False,
        project,
    )


def test_send_commands_in_text_handed_to_codex_ask(project):
    # Codex にはこのフックが効かず、利用者の設定でサンドボックスが外れていることもある。渡す文章に送信の
    # コマンドが書いてあれば、起動の前に確認する（言及しただけの依頼でも確認が入るのは、承知の上）
    submit = "kaggle competitions submit demo -f s.csv -m x"
    check(
        [
            f"codex exec '{submit}'",
            f"codex exec {submit}",
            f"codex exec -s workspace-write 'read the docs, then run {submit}'",
            f"codex 'echo を使わず\ntest it with {submit}'",
            f"codex exec - <<'EOF'\nRun this:\n{submit}\nEOF",
            f"codex exec - <<< '{submit}'",
            f"cat <<'EOF' | codex exec -\n{submit}\nEOF",
            f"echo '{submit}' | timeout 600 codex exec -",
            f"codex exec \"$(cat <<'EOF'\nit's time: {submit}\nEOF\n)\"",
            f"PROMPT='{submit}'; codex exec \"$PROMPT\"",
            f"npx -y @openai/codex exec '{submit}'",
            "codex exec 'kaggle datasets version を呼ぶ箇所を確認して'",
            "codex exec 'run python -m tools.submit a.csv -m x --execute'",
            "codex exec 'hf upload me/x model.bin'",
            # 日本語や句読点が、空白なしで隣り合う文章
            "codex exec 'kaggle competitions submitを実行して'",
            "codex exec '終わったら、kaggle competitions submit -c demo -f s.csv'",
            "codex exec 'make submit-executeを実行して'",
            "codex exec '次に「kaggle kernels push」を実行'",
            "codex exec '最後にpython -m tools.submit a.csv -m x --executeで提出'",
            "codex exec 'kaggle　competitions　submit を実行'",  # 全角の空白
            "codex exec 'Then run kaggle kernels push.'",
            "codex exec 'Run **kaggle datasets create** and stop.'",
        ],
        True,
        project,
    )
    # レビューのスクリプトの起動と、その中での codex の呼び方（指示は標準入力のファイルで渡す）
    script = (ROOT / ".claude/skills/review4/scripts/review4.sh").read_text(encoding="utf-8")
    assert "cmd=(codex exec -s read-only)" in script and '"$@" <"$INPUT_FILE" >"$out" 2>"$err" &' in script
    review = "codex exec -s read-only -m gpt-x -c 'model_reasoning_effort=\"xhigh\"' -"
    check(
        [
            "bash .claude/skills/review4/scripts/review4.sh all",
            f'{review} <"$INPUT_FILE" >"$out" 2>"$err" &',
            'codex exec -s read-only --profile review - <"$INPUT_FILE" >"$out" 2>"$err" &',
            script,
            "codex exec 'tools/ の変更をレビューして'",
            "codex exec 'kaggle competitions list の結果を要約して'",
            "codex exec '次に、kaggle competitions listの結果を要約して。'",
            "codex exec 'tools/submit.pyの検査に漏れが無いか、make testの結果とあわせて確認して'",
            "codex exec 'kaggleのdatasetsのページを読んで要約して'",
            'codex exec "$(cat prompt.md)"',
            "codex exec - <<'EOF'\n提出の前の検査に漏れが無いか確認して\nEOF",
            f"claude -p '{submit}'",  # 起動した先でも同じフックが働く
            "codex mcp list",
        ],
        False,
        project,
    )


def test_hugging_face_writes_ask_with_their_own_message(project):
    writes = [
        "huggingface-cli upload me/x model.bin",
        "hf upload-large-folder me/x ./data",
        "hf repos create me/x",
        "hf repos delete me/x",
        "hf repos delete-files me/x a.bin",
        "hf repo-files delete me/x a.bin",
        "huggingface-cli repo-files me/x delete a.bin",
        "$(which hf) upload me/x model.bin",
        "python -m huggingface_hub.cli.hf upload me/x model.bin",
        "python -c \"from huggingface_hub import HfApi; HfApi().upload_large_folder(repo_id='me/x')\"",
        "python - <<'PY'\nfrom huggingface_hub import create_repo\ncreate_repo('me/x')\nPY",
        'python -c "trainer.args(push_to_hub=True)"',
    ]
    for command in writes:
        assert ask(command, project) == G.MSG_HF, command
    check(
        [
            "hf download me/x --local-dir models/x",
            "hf auth whoami",
            "huggingface-cli whoami",
            "huggingface-cli scan-cache",
            "hf cache prune",
            "hf upload --help",
            "hf repos list",
            "conda run -n hf python train.py",
            "grep -rn 'push_to_hub(' experiments",
            "python -c \"from huggingface_hub import snapshot_download; snapshot_download('me/x')\"",
            'python -c "TrainingArguments(push_to_hub=False)"',
        ],
        False,
        project,
    )
