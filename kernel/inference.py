"""コードコンペ用の推論スクリプト（Kaggle の script kernel として実行する雛形）。

設計ドキュメント: docs/agentic_kaggle.md（「コードコンペの経路」）
関連: kernel/README.md, tools/push_kaggle.py（コードとこのスクリプトの送信）,
      experiments/<exp>/pipeline.py（学習と同じ処理をここから呼ぶ）, tests/test_tools_misc.py

ローカルでも Kaggle でも同じコードが動くよう、パスは引数で受ける:
  python kernel/inference.py --exp exp000_sample --run 001 --code-dir . --output-dir tmp/kaggle_out

Kaggle 上では引数なしで動く（/kaggle/input 以下からコードとデータを探す）。

学習のときと同じ結果になるよう、次の3つを学習と共有する（ここに書き写さない）:
  - 処理: experiments/<exp>/pipeline.py の `run` をそのまま呼ぶ
  - 設定: 学習の記録（output/experiments/<exp>/<run>/results.json の config）を使う。学習で実際に
          使われた値なので、コマンドラインで上書きした run（001_seed=1 など）も再現できる。
          記録が無ければ experiments/<exp>/exp/<run>.yaml を読み直す。このときは Hydra と同じ結果に
          なると言い切れる書き方だけを受け付け、それ以外は止める（近い値で黙って進めない）
  - fold: コードの Dataset に入っている共有 fold 表（output/folds/）を使う。無ければ、設定と同じ
          条件で作る（分割方法・seed・group は pipeline が渡すものを使う）
どれを使ったかは実行時に表示する。
"""

from __future__ import annotations

import argparse
import dataclasses
import enum
import importlib
import json
import os
import re
import shutil
import sys
import time
import types
import typing
from pathlib import Path, PurePath

os.environ.setdefault("WANDB_MODE", "offline")  # インターネット不可の環境で wandb が止まらないようにする

# TODO(competition): コンペに合わせて書き換える
COMPETITION = "<slug>"  # コンペの slug（/kaggle/input 以下のデータのフォルダ名）
EXP = "exp000_sample"  # 使う実験フォルダ
RUN = "001"  # 使う設定（experiments/<EXP>/exp/<RUN>.yaml）。"default" なら ExpConfig の既定値
CODE_DATASET = "<slug>-code"  # tools/push_kaggle.py code で送った Dataset 名
KAGGLE_INPUT = Path("/kaggle/input")
KAGGLE_WORKING = Path("/kaggle/working")


def find_input(name: str, root: Path = KAGGLE_INPUT, max_depth: int = 3) -> Path | None:
    """/kaggle/input 以下から `name` という名前のフォルダを探す。

    入力の置き場所（/kaggle/input/<name> か /kaggle/input/competitions/<name> など）が
    変わっても動くよう、決め打ちせずに探す。
    """
    if not root.is_dir():
        return None
    level = [root]
    for _ in range(max_depth):
        children = [child for parent in level for child in sorted(parent.iterdir()) if child.is_dir()]
        for child in children:
            if child.name == name:
                return child
        level = children
    return None


# ---- 設定の復元 ----------------------------------------------------------------

# Hydra（OmegaConf）が小数として読む書き方。PyYAML の既定は `1e-3` や `1.5e3` を文字列として読む
_FLOAT = re.compile(
    r"""^(?:
     [-+]?(?:[0-9][0-9_]*)\.[0-9_]*(?:[eE][-+]?[0-9]+)?
    |[-+]?(?:[0-9][0-9_]*)(?:[eE][-+]?[0-9]+)
    |\.[0-9_]+(?:[eE][-+][0-9]+)?
    |[-+]?[0-9][0-9_]*(?::[0-5]?[0-9])+\.[0-9_]*
    |[-+]?\.(?:inf|Inf|INF)
    |\.(?:nan|NaN|NAN))$""",
    re.X,
)
_TRUE, _FALSE = ("yes", "y", "on", "true"), ("no", "n", "off", "false")
_ALLOWED_DEFAULTS = ("default@_here_", "_self_")  # これ以外の defaults は、Hydra 無しでは再現できない


def _fail(where: str, text: str) -> typing.NoReturn:
    raise SystemExit(
        f"{where}: {text}\n"
        "学習と同じ設定だと確かめられないので止めました。この run をローカルで学習し、その記録"
        "（output/experiments/<exp>/<run>/results.json）を `tools/push_kaggle.py code --exp <exp>` で一緒に送ると、"
        "学習で使われた値がそのまま使われます"
    )


def _yaml_loader():
    """Hydra（OmegaConf）と同じ読み方をする YAML ローダー。

    PyYAML の既定との違いは3つ: 小数点や符号の無い指数表記（1e-3、1.5e3）を数値として読む、
    日付らしい文字列を日付型に変えない、同じ項目が2回書かれていたらエラーにする。
    """
    import yaml  # Kaggle のイメージに入っている。Hydra は推論側では使わない

    class Loader(yaml.SafeLoader):
        def construct_mapping(self, node, deep=False):
            seen = set()
            for key_node, _ in node.value:
                if key_node.tag != yaml.resolver.BaseResolver.DEFAULT_SCALAR_TAG:
                    continue
                if key_node.value in seen:
                    raise yaml.constructor.ConstructorError(
                        "while constructing a mapping",
                        node.start_mark,
                        f"found duplicate key {key_node.value}",
                        key_node.start_mark,
                    )
                seen.add(key_node.value)
            return super().construct_mapping(node, deep=deep)

    Loader.yaml_implicit_resolvers = {
        key: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:timestamp"]
        for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
    }
    Loader.add_implicit_resolver("tag:yaml.org,2002:float", _FLOAT, list("-+0123456789."))
    return Loader


def _hints(cls) -> dict:
    try:
        return typing.get_type_hints(cls)
    except Exception:  # 解決できない型注釈（前方参照など）は、既定値の型から決める
        return {}


def _scalar(hint, value, where: str):
    """1つの値を、宣言された型に合わせる。規則は OmegaConf の型付きの項目と同じ。"""
    if isinstance(hint, type) and issubclass(hint, enum.Enum):
        if isinstance(value, hint):
            return value
        if isinstance(value, str) and value in hint.__members__:
            return hint[value]
        try:
            return hint(value)
        except ValueError:
            _fail(where, f"{value!r} は {hint.__name__} の値（{list(hint.__members__)}）ではありません")
    if hint is bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, int):
            return value != 0
        if isinstance(value, str):
            text = value.strip().lower()
            if text in _TRUE or text in _FALSE:
                return text in _TRUE
            try:
                return int(text) != 0
            except ValueError:
                pass
        _fail(where, f"{value!r} を真偽値として読めません")
    if hint is int:
        if type(value) is int:
            return value
        if isinstance(value, str):
            try:
                return int(value)
            except ValueError:
                pass
        _fail(where, f"{value!r} を整数として読めません")
    if hint is float:
        if type(value) in (int, float):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                pass
        _fail(where, f"{value!r} を数値として読めません")
    if hint is str:
        if isinstance(value, (dict, list, tuple, bytes)):
            _fail(where, f"{value!r} を文字列として読めません")
        return value if isinstance(value, str) else str(value)
    if isinstance(hint, type) and issubclass(hint, PurePath):
        if isinstance(value, (str, PurePath)):
            return hint(value)
        _fail(where, f"{value!r} をパスとして読めません")
    return value  # 型が分からない項目は、読んだ値のまま


def _coerce(hint, current, value, where: str, merge_dicts: bool):
    """value を、項目の型 hint（分からなければ既定値 current の型）に合わせて返す。"""
    if isinstance(value, str) and "${" in value:
        _fail(where, f"補間（{value}）は Hydra が無いと解決できません")
    if value == "???":
        _fail(where, "値が未設定（???）です")
    origin, args = typing.get_origin(hint), typing.get_args(hint)
    if origin in (typing.Union, types.UnionType):
        options = [a for a in args if a is not type(None)]
        if value is None:
            if len(options) == len(args):
                _fail(where, "null は入れられない項目です")
            return None
        return _coerce(options[0], current, value, where, merge_dicts) if len(options) == 1 else value
    if hint is None or hint is typing.Any:
        if current is None:
            return value
        hint, origin, args = type(current), None, ()
    if value is None:
        _fail(where, "null は入れられない項目です")
    if dataclasses.is_dataclass(hint):
        if not isinstance(value, dict):
            _fail(where, "入れ子の設定は「項目: 値」の形で書いてください")
        base = current if dataclasses.is_dataclass(current) and not isinstance(current, type) else hint
        return overlay(base, value, where, merge_dicts=merge_dicts)
    kind = origin or hint
    if kind in (list, tuple) or (isinstance(kind, type) and issubclass(kind, (list, tuple))):
        if not isinstance(value, (list, tuple)):
            _fail(where, f"{value!r} は並び（[a, b, ...]）ではありません")
        element = args[0] if args else None
        items = [_coerce(element, None, item, f"{where}[{i}]", merge_dicts) for i, item in enumerate(value)]
        return tuple(items) if kind is tuple else items
    if kind is dict or (isinstance(kind, type) and issubclass(kind, dict)):
        if not isinstance(value, dict):
            _fail(where, f"{value!r} は「項目: 値」の形ではありません")
        key_hint, value_hint = args if len(args) == 2 else (None, None)
        merged = dict(current) if merge_dicts and isinstance(current, dict) else {}
        for raw_key, item in value.items():
            key = _scalar(key_hint, raw_key, f"{where} のキー {raw_key!r}") if key_hint is not None else raw_key
            merged[key] = _coerce(value_hint, merged.get(key), item, f"{where}.{raw_key}", merge_dicts)
        return merged
    return _scalar(hint, value, where)


def overlay(base, values, where: str, *, merge_dicts: bool):
    """dataclass（インスタンスかクラス）に values を重ねた、新しいインスタンスを返す。

    入れ子の dataclass は項目ごとに重ねる。dict は merge_dicts=True なら項目ごとに重ね（Hydra が
    yaml を既定値に重ねるときと同じ）、False なら丸ごと置き換える（学習の記録は完全な値なので）。
    """
    cls = base if isinstance(base, type) else type(base)
    if not dataclasses.is_dataclass(cls):
        _fail(where, f"{cls.__name__} が dataclass ではありません")
    if not isinstance(values, dict):
        _fail(where, "設定は「項目: 値」の形で書いてください")
    known = [f.name for f in dataclasses.fields(cls)]
    unknown = sorted(str(key) for key in set(values) - set(known))
    if unknown:
        _fail(where, f"{cls.__name__} に無い項目があります: {unknown}")
    if isinstance(base, type):
        try:
            base = cls()
        except TypeError:
            base = None  # 既定値の無い項目を持つ設定。渡された値だけで作る
    hints = _hints(cls)
    changed = {
        name: _coerce(hints.get(name), getattr(base, name, None), value, f"{where}.{name}", merge_dicts)
        for name, value in values.items()
    }
    try:
        return dataclasses.replace(base, **changed) if base is not None else cls(**changed)
    except TypeError as exc:
        _fail(where, f"{cls.__name__} を作れません（{exc}）")


def load_run_config(pipeline, exp_dir: Path, run: str):
    """ExpConfig の既定値に、exp/<run>.yaml を重ねた設定を返す（学習の記録が無いときの経路）。

    Hydra が `exp=<run>` で読み込むのと同じ結果になると言い切れる書き方だけを受け付ける:
    defaults は `default@_here_`（と `_self_`）だけ、補間（${...}）なし、ExpConfig にある項目だけ。
    値は Hydra と同じ規則で読み、宣言された型に合わせる（`lr: 1e-3` は数値、`seed: "7"` は整数）。
    """
    cfg = pipeline.ExpConfig()
    if run == "default":
        return cfg
    path = exp_dir / "exp" / f"{run}.yaml"
    if not path.is_file():
        raise SystemExit(f"設定ファイルがありません: {path}（--run か RUN を確認）")
    import yaml

    try:
        overrides = yaml.load(path.read_text(encoding="utf-8"), Loader=_yaml_loader())  # noqa: S506 SafeLoader の派生
    except yaml.YAMLError as exc:
        _fail(str(path), f"YAML として読めません（{exc}）")
    overrides = {} if overrides is None else overrides
    if not isinstance(overrides, dict):
        _fail(str(path), "設定は「項目: 値」の形で書いてください")
    defaults = overrides.pop("defaults", None)
    if defaults is not None and (
        not isinstance(defaults, list) or any(item not in _ALLOWED_DEFAULTS for item in defaults)
    ):
        _fail(
            str(path),
            f"defaults に {list(_ALLOWED_DEFAULTS)} 以外の指定があります（{defaults!r}）。Hydra 無しでは再現できません",
        )
    return overlay(cfg, overrides, path.name, merge_dicts=True)


def read_recorded_config(path: Path) -> dict | None:
    """学習の記録（results.json）から、学習で使われた設定を読む。記録が無ければ None。"""
    if not path.is_file():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        config = record.get("config")
    except (OSError, ValueError, AttributeError) as exc:
        raise SystemExit(f"学習の記録 {path} を読めません（{exc}）。壊れた記録を消すか、学習し直してください") from exc
    return config if isinstance(config, dict) and config else None


def resolve_config(pipeline, code_dir: Path, exp: str, run: str):
    """推論に使う設定と、その出どころの説明を返す。

    1. 学習の記録（output/experiments/<exp>/<run>/results.json の config）があれば、それを使う。
       学習で実際に使われた値（コマンドラインでの上書きを含む）なので、学習と必ず一致する
    2. 無ければ experiments/<exp>/exp/<run>.yaml を読み直す（load_run_config を参照）
    """
    exp_dir = code_dir / "experiments" / exp
    yaml_path = exp_dir / "exp" / f"{run}.yaml"
    record_path = code_dir / "output" / "experiments" / exp / run / "results.json"
    recorded = read_recorded_config(record_path)
    if recorded is None:
        if run != "default" and not yaml_path.is_file():
            raise SystemExit(
                f"{exp}/{run} の設定が見つかりません。学習の記録（{record_path}）も、設定ファイル（{yaml_path}）もありません。"
                "コマンドラインで上書きして学習した run（001_seed=1 など）は、学習の記録を一緒に送ってください"
            )
        source = "ExpConfig の既定値" if run == "default" else f"{yaml_path}（学習の記録が無いので、読み直しました）"
        return load_run_config(pipeline, exp_dir, run), source

    cfg = overlay(pipeline.ExpConfig, recorded, f"{record_path} の config", merge_dicts=False)
    source = f"学習の記録 {record_path}（学習で使われた値）"
    added = sorted(f.name for f in dataclasses.fields(cfg) if f.name not in recorded)
    if added:
        source += f"。注意: 記録に無い項目は既定値を使います（学習のあとでコードに足された項目）: {added}"
    if yaml_path.is_file():
        try:
            differs = load_run_config(pipeline, exp_dir, run) != cfg
        except SystemExit:
            differs = False  # yaml を読み直せないときは比べない（使うのは記録のほう）
        if differs:
            source += f"。注意: {yaml_path.name} の内容は、この記録と違います（学習のあとで変更されています。記録のほうを使います）"
    return cfg, source


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--exp", default=EXP, help="experiments/ 以下のフォルダ名")
    parser.add_argument("--run", default=RUN, help='設定の番号（exp/<run>.yaml）。"default" は既定値')
    parser.add_argument("--competition", default=COMPETITION, help="コンペの slug（Kaggle 上で入力を探すのに使う）")
    parser.add_argument("--code-dir", type=Path, default=None, help="utils/ や experiments/ があるフォルダ")
    parser.add_argument("--input-dir", type=Path, default=None, help="コンペのデータがあるフォルダの親（input/）")
    parser.add_argument("--output-dir", type=Path, default=None, help="submission.csv の出力先")
    return parser.parse_args(argv)


def main(argv=None) -> None:
    started = time.time()
    args = parse_args(argv)
    on_kaggle = KAGGLE_WORKING.is_dir()

    code_dir = args.code_dir or (find_input(CODE_DATASET) if on_kaggle else Path.cwd())
    if code_dir is None or not (code_dir / "utils").is_dir():
        raise SystemExit(f"コードが見つかりません: {code_dir}（CODE_DATASET か --code-dir を確認）")
    code_dir = code_dir.resolve()
    sys.path.insert(0, str(code_dir))
    output_dir = args.output_dir or (KAGGLE_WORKING if on_kaggle else Path("tmp/kaggle_out"))
    output_dir.mkdir(parents=True, exist_ok=True)
    if args.input_dir is not None:
        input_dir = args.input_dir
    elif on_kaggle:
        # pipeline.load_data は <input_dir>/<slug>/ を読む。Kaggle 上の置き場所は探して決める
        competition_dir = None if "<" in args.competition else find_input(args.competition)
        input_dir = competition_dir.parent if competition_dir else KAGGLE_INPUT
    else:
        input_dir = code_dir / "input"

    pipeline = importlib.import_module(f"experiments.{args.exp}.pipeline")
    cfg, source = resolve_config(pipeline, code_dir, args.exp, args.run)
    print(f"設定: {source}")
    if getattr(cfg, "debug", False):
        raise SystemExit("debug=true の設定では提出ファイルを作りません（1 fold だけの予測になるため）")

    # 学習のときと同じ fold 表を使う。コードの Dataset に入っていればそれを読む（読み取り専用でよい）
    work_dir = output_dir / "work"
    shipped = code_dir / "output" / "folds"
    fold_name = getattr(cfg, "fold_name", None)
    has_table = fold_name is not None and (shipped / f"{fold_name}.csv").is_file()
    folds_dir = shipped if has_table else work_dir / "folds"
    if has_table:
        print(f"fold 表: {shipped / f'{fold_name}.csv'}（学習と同じ表）")
    else:
        print("fold 表: コードの中に無いので、設定と同じ条件で作ります（学習時と同じ表になるとは限りません）")

    # TODO(competition): 重いモデルはローカルで学習し、tools/upload_model.py で送った重みを
    # ここで読み込んで予測するだけにする。下は「ノートブックの中で学習し直す」軽いモデル向けの形。
    cv = pipeline.run(
        cfg,
        exp_name=f"{args.exp}/{args.run}",
        output_dir=work_dir,
        input_dir=input_dir,
        folds_dir=folds_dir,
    )
    print(f"CV {cv.metric_name}={cv.cv_score:.6g}（ノートブック内での再学習）")
    if cv.is_partial:
        print(f"注意: fold {cv.used_folds} だけで学習した予測です（全 fold は {cv.all_folds}）")

    produced = work_dir / "submission.csv"  # 形式の検査は pipeline.run（utils/runner.py）が済ませている
    if not produced.is_file():
        raise SystemExit("submission.csv が作られませんでした（pipeline.run が make_submission を渡しているか確認）")
    shutil.copyfile(produced, output_dir / "submission.csv")
    print(f"submission.csv を書き出しました: {output_dir}（{time.time() - started:.1f} 秒）")


if __name__ == "__main__":
    main()
