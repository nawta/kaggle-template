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
