"""build_paste_comment renders the full Markdown body."""
from __future__ import annotations

import pytest

from speech_spoof_bench import badge

_ARENA_URL = "https://huggingface.co/spaces/Org/Arena"

_SUBMISSION = {
    "schema_version": 4,
    "system": {
        "name": "AASIST",
        "slug": "aasist",
        "description": "x",
        "code": "https://x",
        "checkpoint": "https://x",
        "paper": {"arxiv_id": "2110.01200", "url": "https://x", "bibtex": "@x{1, }"},
    },
    "dataset": {"id": "Org/ASVspoof2019_LA", "revision": "abc1234", "split": "test"},
    "scores": {"eer_percent": 1.23, "n_trials": 71237, "n_skipped": 0},
    "artifact": {
        "scores_url": "https://huggingface.co/u/r/resolve/abc1234/.eval_results/Org/ASVspoof2019_LA/scores.txt",
        "scores_sha256": "0" * 64,
        "bench_version": "speech-spoof-bench==0.1.0",
    },
    "submitter": {"hf_username": "u", "contact": "u@example.com"},
    "submitted_at": "2026-05-23",
}


def _build():
    return badge.build_paste_comment(
        _SUBMISSION,
        arena_url=_ARENA_URL,
        dataset_canonical_id="Org/ASVspoof2019_LA",
        primary_metric="eer_percent",
        submission_path="submissions/aasist.yaml",
        merge_sha="deadbeefcafe1234",
        gh_run_url="https://github.com/lab260ru/speech_spoof_bench/actions/runs/9",
    )


def test_includes_sentinel_with_sha_and_path():
    body = _build()
    assert "<!-- ssb:badge --> sha=deadbeefcafe1234 path=submissions/aasist.yaml" in body


def test_includes_result_yaml_block():
    body = _build()
    assert "schema_version: 1" in body
    assert "slug: aasist" in body


def test_includes_upload_one_liner():
    body = _build()
    assert "huggingface-cli upload" in body
    assert ".eval_results/Org/ASVspoof2019_LA/result.yaml" in body


def test_includes_live_dataset_badge():
    body = _build()
    host = "speechantispoofingbenchmarks-speechantispoofingarena.hf.space"
    assert (f"https://img.shields.io/endpoint?url=https://{host}"
            "/badge/aasist/dataset/ASVspoof2019_LA.json") in body
    assert "img.shields.io/badge/EER" not in body  # no static, frozen value badge


def test_badge_links_back_to_arena_with_slug():
    body = _build()
    assert f"]({_ARENA_URL}?system=aasist)" in body


def test_includes_ci_run_footer():
    body = _build()
    assert "https://github.com/lab260ru/speech_spoof_bench/actions/runs/9" in body


def test_raises_when_primary_metric_absent_from_scores():
    sub = {**_SUBMISSION, "scores": {"n_trials": 1, "n_skipped": 0}}
    with pytest.raises(badge.BadgeError):
        badge.build_paste_comment(
            sub, arena_url=_ARENA_URL,
            dataset_canonical_id="Org/Foo", primary_metric="eer_percent",
            submission_path="submissions/x.yaml", merge_sha="abc1234",
            gh_run_url="https://gh/run",
        )


def test_long_float_value_rounded_in_alt_text():
    """The badge alt text shows the rounded value; result.yaml keeps full precision."""
    sub = {**_SUBMISSION,
           "scores": {"eer_percent": 49.870836165873556, "n_trials": 1, "n_skipped": 0}}
    body = badge.build_paste_comment(
        sub, arena_url=_ARENA_URL,
        dataset_canonical_id="Org/ASVspoof2019_LA", primary_metric="eer_percent",
        submission_path="submissions/x.yaml", merge_sha="abc1234",
        gh_run_url="https://gh/run",
    )
    assert "[![EER% 49.87 on ASVspoof2019_LA]" in body
    assert "49.870836165873556" in body


def test_hyphenated_dataset_in_live_badge_path():
    body = badge.build_paste_comment(
        _SUBMISSION, arena_url=_ARENA_URL,
        dataset_canonical_id="Org/CD-ADD", primary_metric="eer_percent",
        submission_path="submissions/x.yaml", merge_sha="abc1234",
        gh_run_url="https://gh/run",
    )
    assert "/badge/aasist/dataset/CD-ADD.json" in body


@pytest.mark.parametrize("value,expected", [
    (49.870836165873556, "49.87"),
    (1.23, "1.23"),
    (1.20, "1.2"),
    (1.0, "1"),
    (0.0, "0"),
    (3.14159, "3.14"),
    (99.99, "99.99"),
])
def test_fmt_value(value, expected):
    assert badge._fmt_value(value) == expected


def test_comment_includes_tier_and_rank_endpoint_badges():
    body = _build()
    host = "speechantispoofingbenchmarks-speechantispoofingarena.hf.space"
    assert f"https://img.shields.io/endpoint?url=https://{host}/badge/aasist/tier.json" in body
    assert f"https://img.shields.io/endpoint?url=https://{host}/badge/aasist/rank.json" in body
    assert body.count("?system=aasist)") >= 3  # dataset + tier + rank click targets


def test_endpoint_badge_md_builder():
    md = badge._endpoint_badge_md("arena tier", "aasist", "tier")
    assert md.startswith("[![arena tier](https://img.shields.io/endpoint?url=")
    assert "/badge/aasist/tier.json" in md
    assert md.endswith(f"({badge.ARENA_URL}?system=aasist)")


def _build_for(sub):
    return badge.build_paste_comment(
        sub, arena_url=_ARENA_URL, dataset_canonical_id="Org/ASVspoof2019_LA",
        primary_metric="eer_percent", submission_path="submissions/m1.yaml",
        merge_sha="deadbeefcafe1234", gh_run_url="https://x/runs/9",
    )


def test_paperless_system_gets_no_paper_note():
    sub = {**_SUBMISSION, "system": {k: v for k, v in _SUBMISSION["system"].items() if k != "paper"}}
    body = _build_for(sub)
    assert "No paper attached" in body
    assert "Unpublished / Proprietary" in body


def test_system_with_paper_has_no_paper_note():
    assert "No paper attached" not in _build_for(_SUBMISSION)


def test_hyphenated_dataset_name_is_escaped_for_shields():
    # shields treats a single '-' as a segment separator → CD-ADD badge 404'd.
    url = badge._shields_url("EER%", "CD-ADD", "1.2", "green")
    assert "CD--ADD" in url
    assert url.endswith("-1.2%25-green")
