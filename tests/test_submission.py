import numpy as np
import pandas as pd
import pytest

from utils.submission import assert_valid_submission, check_submission_file, validate_submission


@pytest.fixture
def sample():
    return pd.DataFrame({"id": [10, 11, 12], "target": [0.0, 0.0, 0.0]})


def test_matching_file_has_no_problems(sample):
    sub = sample.assign(target=[0.1, 0.2, 0.3])
    assert validate_submission(sub, sample) == []
    assert_valid_submission(sub, sample)


@pytest.mark.parametrize(
    ("make", "message"),
    [
        (lambda s: s.rename(columns={"target": "pred"}), "足りない列"),
        (lambda s: s.assign(extra=1), "余分な列"),
        (lambda s: s[["target", "id"]], "列の順番"),
        (lambda s: s.iloc[:2], "行数"),
        (lambda s: s.assign(id=[10, 11, 99]), "id の集合"),
        (lambda s: s.assign(id=[10, 10, 12]), "重複"),
        (lambda s: s.iloc[[2, 0, 1]], "並び"),
        (lambda s: s.assign(target=[0.1, np.nan, 0.3]), "欠損"),
        (lambda s: s.assign(target=[0.1, np.inf, 0.3]), "無限大"),
        (lambda s: s.assign(target=["a", "b", "c"]), "型"),
    ],
)
def test_each_kind_of_mismatch_is_reported(sample, make, message):
    problems = validate_submission(make(sample.assign(target=[0.1, 0.2, 0.3])), sample)
    assert any(message in p for p in problems), problems


def test_order_check_can_be_turned_off(sample):
    sub = sample.assign(target=[0.1, 0.2, 0.3]).iloc[[2, 0, 1]]
    assert validate_submission(sub, sample, check_order=False) == []


def test_string_labels_are_accepted_when_sample_has_strings():
    sample = pd.DataFrame({"id": [1, 2], "label": ["cat", "cat"]})
    assert validate_submission(pd.DataFrame({"id": [1, 2], "label": ["dog", "cat"]}), sample) == []


def test_file_level_check_reports_missing_files(tmp_path, sample):
    sample.to_csv(tmp_path / "sample_submission.csv", index=False)
    assert (
        "提出ファイルがありません" in check_submission_file(tmp_path / "no.csv", tmp_path / "sample_submission.csv")[0]
    )
    sample.to_csv(tmp_path / "sub.csv", index=False)
    assert check_submission_file(tmp_path / "sub.csv", tmp_path / "sample_submission.csv") == []
    assert "sample_submission がありません" in check_submission_file(tmp_path / "sub.csv", tmp_path / "x.csv")[0]


def test_assert_raises_with_all_problems_listed(sample):
    with pytest.raises(ValueError, match="行数"):
        assert_valid_submission(sample.iloc[:1], sample)


def test_formats_that_repeat_ids_or_leave_cells_empty_follow_the_sample():
    # 1つの id に複数行ある形式や、空欄を許す列は、sample_submission と同じ形なら誤りにしない
    sample = pd.DataFrame({"id": ["a", "a", "b"], "rank": [1, 2, 1], "note": [np.nan, np.nan, np.nan]})
    good = pd.DataFrame({"id": ["a", "a", "b"], "rank": [2, 1, 1], "note": [np.nan, "x", np.nan]})
    assert validate_submission(good, sample) == []
    uneven = pd.DataFrame({"id": ["a", "b", "b"], "rank": [1, 1, 2], "note": [np.nan] * 3})
    assert any("id ごとの行数" in p for p in validate_submission(uneven, sample))
    # sample に重複や欠損が無い普通の形式では、これまでどおり誤りとして報告する
    plain = pd.DataFrame({"id": [1, 2, 3], "target": [0.0, 0.0, 0.0]})
    assert any("重複" in p for p in validate_submission(plain.assign(id=[1, 1, 3]), plain))
    assert any("欠損" in p for p in validate_submission(plain.assign(target=[0.1, np.nan, 0.3]), plain))


def test_file_level_check_compares_ids_as_text(tmp_path):
    (tmp_path / "sample.csv").write_text("id,target\n001,0\n002,0\n")
    (tmp_path / "padded.csv").write_text("id,target\n001,0.5\n002,0.25\n")
    (tmp_path / "stripped.csv").write_text("id,target\n1,0.5\n2,0.25\n")  # pandas が id を数値として書き直した状態
    assert check_submission_file(tmp_path / "padded.csv", tmp_path / "sample.csv") == []
    problems = check_submission_file(tmp_path / "stripped.csv", tmp_path / "sample.csv")
    assert any("id の集合" in p for p in problems)
    (tmp_path / "empty.csv").write_text("")
    assert "読めません" in check_submission_file(tmp_path / "empty.csv", tmp_path / "sample.csv")[0]
    (tmp_path / "no_id.csv").write_text("row,target\n1,0.5\n")
    assert "読めません" in check_submission_file(tmp_path / "no_id.csv", tmp_path / "sample.csv")[0]
