"""Bash のガード（.claude/hooks/guard_bash.py）の判定を、関数を直接呼んで確かめる。

フックとして起動したときの入出力（標準入力の JSON、ask の出力、文字コード）は tests/test_hooks.py が
確かめる。ここでは「どのコマンドで確認を求め、どのコマンドを通すか」の一覧を持つ。
一覧に足すときは、止めたい理由（何が取り消せないのか）か、止めたくない理由（日常の操作）を横に書く。
"""

import importlib.util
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
