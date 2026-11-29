import json

import pytest

from invoice_exception_agent import Decision, Policy, run
from invoice_exception_agent.cli import main
from invoice_exception_agent.generate import SCENARIOS, generate
from invoice_exception_agent.io import read_dataset, write_dataset
from invoice_exception_agent.metrics import baseline_strict_match, score
from invoice_exception_agent.models import MatchContext, Proposal


def test_generation_is_deterministic():
    a, b, c = generate(seed=5, n=200), generate(seed=5, n=200), generate(seed=6, n=200)
    assert a.invoices == b.invoices and a.labels == b.labels
    assert a.invoices != c.invoices


def test_generation_covers_every_scenario():
    labels = generate(seed=1, n=1000).labels
    assert {s for s, _ in labels.values()} == set(SCENARIOS)


def test_generated_ranges_reject_unsupported_confidence():
    with pytest.raises(ValueError):
        generate(n=10, policy=Policy(min_confidence=0.95))


def test_agent_matches_labels_and_beats_baseline():
    ds = generate(seed=7, n=500)
    records = run(ds)
    agent = score({r.invoice_id: r.final for r in records}, ds.labels)
    strict = score(baseline_strict_match(ds), ds.labels)
    assert agent["bad_released"] == 0
    assert agent["accuracy"] == 1.0
    assert strict["accuracy"] < agent["accuracy"]
    assert strict["bad_released"] > 0


def test_verify_catches_a_faulty_judge():
    """A judge that approves everything must not get a bad invoice released."""

    class ApproveAll:
        def judge(self, invoice, ctx: MatchContext) -> Proposal:
            return Proposal(Decision.RELEASE, ())

    ds = generate(seed=3, n=400)
    records = run(ds, judge=ApproveAll())
    result = score({r.invoice_id: r.final for r in records}, ds.labels)
    assert result["bad_released"] == 0


def test_dataset_survives_csv_round_trip(tmp_path):
    ds = generate(seed=2, n=100)
    write_dataset(ds, tmp_path)
    again = read_dataset(tmp_path)
    assert again.invoices == ds.invoices
    assert again.labels == ds.labels
    assert [r.final for r in run(again)] == [r.final for r in run(ds)]


def test_cli_demo_writes_all_outputs(tmp_path, capsys):
    assert main(["demo", "--seed", "1", "--n", "120", "--out", str(tmp_path)]) == 0
    assert "agent accuracy" in capsys.readouterr().out
    for name in ("decisions.jsonl", "report.md", "metrics.json"):
        assert (tmp_path / name).exists()
    lines = (tmp_path / "decisions.jsonl").read_text().splitlines()
    assert len(lines) == 120
    assert {"invoice_id", "proposed", "final", "reasons"} <= json.loads(lines[0]).keys()


def test_cli_generate_then_run(tmp_path):
    data, out = tmp_path / "data", tmp_path / "out"
    assert main(["generate", "--n", "80", "--out", str(data)]) == 0
    assert main(["run", "--data", str(data), "--out", str(out)]) == 0
    assert (out / "decisions.jsonl").exists()


def test_cli_reports_bad_input_without_traceback(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["run", "--data", str(tmp_path / "missing"), "--out", str(tmp_path)])
    assert exc.value.code == 2
    assert "error:" in capsys.readouterr().err
