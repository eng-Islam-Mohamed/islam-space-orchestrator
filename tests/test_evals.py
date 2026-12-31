"""The numbers in the README must be the numbers that the evals give. No AI is used."""

import importlib.util
from pathlib import Path

import pytest

from islam_space_orchestrator import quality

ROOT = Path(__file__).parents[1]
if not (ROOT / "evals").is_dir():
    pytest.skip("The evals are not part of this copy.", allow_module_level=True)

spec = importlib.util.spec_from_file_location("evals_run", ROOT / "evals/run.py")
evals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evals)


def test_the_shop_results_are_the_published_ones():
    result = evals.shop()
    assert [(x["bugs"], x["found"], x["fixed"], x["tests_passed"], x["tests"]) for x in result.values()] == [(19, 0, 0, 1, 13), (19, 19, 18, 12, 13), (19, 19, 19, 13, 13)]
    assert result["run-1"]["left"] == ["the exact stock is refused"]


@pytest.mark.filterwarnings("ignore::SyntaxWarning")
def test_the_free_check_still_finds_three_bugs_of_the_shop():
    folder = ROOT / "evals/shop/before"
    files = {path.relative_to(folder).as_posix(): path.read_text(encoding="utf-8") for path in folder.rglob("*.py")}
    assert len(quality.inspect_snapshot(files)["findings"]) == evals.RECORDED["shop"]["free_check_found"] == 3


def test_the_sample_results_are_the_published_ones():
    assert [(x["right"], x["checks"]) for x in evals.sample().values()] == [(0, 11), (6, 11), (11, 11)]


def test_the_planted_errors_are_the_published_ones():
    result = evals.planted()
    assert (len(result), sum(x["fixed"] for x in result.values()), sum(x["planted"] for x in result.values())) == (19, 111, 112)


def test_every_language_has_its_two_files_and_a_check():
    folders = {path.name: path for path in (ROOT / "evals/languages").iterdir()}
    assert set(folders) == set(evals.LANGUAGES) and len(folders) == evals.RECORDED["languages"]["of"] == 25
    for folder in folders.values():
        before, after = ([path.name for path in (folder / side).iterdir()] for side in ("before", "after"))
        assert before == after and len(after) == 1 and any(path.stem.startswith("check") for path in folder.iterdir()), folder.name
    for name, sides in evals.languages(False).items():
        assert sides["after"] is not False and not sides["before"], name


def test_the_readme_repeats_the_results():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for words in ("All 19 found, 18 and 19 fixed", "from 1 of 13 to 12 and 13 of 13", "| 112 planted errors in 19 languages | 111 fixed |", "25 of 25", "6 of 11", "8 of 14"):
        assert words in text, words
