"""walkie-bench: build the data, run pipelines, score submissions."""

from __future__ import annotations

import argparse
import json
import shutil
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

from .arenas import REPO, load_arenas
from .metric import parse_plan, score_plan
from .pipelines.base import Sample, load_pipeline
from .tools import validate_call

DATA = REPO / "data" / "v1"
PRIVATE = REPO / "private"
DEV_EVERY = 5  # every 5th train row is the dev split


def read_split(name: str) -> pd.DataFrame:
    if name == "test":
        answers = pd.read_csv(PRIVATE / "test_labelled.csv")
        return pd.read_csv(DATA / "test.csv")[["id", "input"]].merge(answers, on="id")
    df = pd.read_csv(DATA / "train.csv")
    is_dev = df.index % DEV_EVERY == 0
    return df if name == "train" else df[is_dev]


def schema_ok(raw) -> bool:
    """True if every call in a plan uses a known tool with allowed arguments."""
    if parse_plan(raw) is None:
        return False
    for step in json.loads(raw) if isinstance(raw, str) else raw:
        step = step.get("function", step)  # OpenAI wrapper
        arguments = step.get("arguments") or {}
        if isinstance(arguments, str):
            arguments = json.loads(arguments)
        if validate_call({"name": step["name"], "arguments": arguments}):
            return False
    return True


def score_table(df: pd.DataFrame, predicted: list) -> pd.DataFrame:
    """One scored row per sample, plus whether the plan respects the tool schemas."""
    scored = df.reset_index(drop=True).join(
        pd.DataFrame([score_plan(p, g) for p, g in zip(predicted, df["plan"])])
    )
    scored["schema_ok"] = [float(schema_ok(p)) for p in predicted]
    return scored


def print_report(scored: pd.DataFrame) -> None:
    columns = ["score", "exact", "step_f1", "valid", "schema_ok"]
    print(scored[columns].mean().round(3).to_string())
    tables = [("task", scored), ("style", scored), ("arena", scored)]
    for task in sorted({"gpsr", "multi"} & set(scored["task"])):
        rows = scored[scored["task"] == task]
        tables.append(("kind", rows.assign(kind=rows["kind"].str.split("+")).explode("kind")))  # multi: every twist
    for key, rows in tables:
        table = rows.groupby(key)[["score", "exact", "step_f1"]].mean().round(3)
        print(f"\n{table.assign(rows=rows.groupby(key).size()).to_string()}")


def cmd_fetch(args) -> None:
    from .generation.recorder import fetch_upstream

    fetch_upstream()


def cmd_build(args) -> None:
    from .generation.build import build_test, build_train

    if args.split in ("train", "all"):
        print(len(build_train(DATA)), "train rows ->", DATA)
    if args.split in ("test", "all"):
        print(len(build_test(DATA, PRIVATE)), "test rows ->", DATA, "| answers ->", PRIVATE)


def cmd_bundle(args) -> None:
    """Collect what the host uploads to Kaggle."""
    out = REPO / "dist" / "kaggle"
    shutil.rmtree(out, ignore_errors=True)
    data, host = out / "competition_data", out / "host_only"
    data.mkdir(parents=True)
    host.mkdir()
    for name in ("train.csv", "test.csv", "sample_submission.csv", "arenas.json", "tools.json"):
        shutil.copy(DATA / name, data)
    package = Path(__file__).parent
    shutil.copy(package / "metric.py", data / "walkie_metric.py")
    shutil.copy(package / "prompting.py", data / "walkie_prompting.py")
    shutil.copy(package / "backends.py", data / "walkie_backends.py")
    shutil.copy(package / "toolbox.py", data / "walkie_toolbox.py")
    shutil.copy(package / "checks.py", data / "walkie_checks.py")
    shutil.copy(package / "pipelines" / "rule_based.py", data / "walkie_rules.py")
    shutil.copy(PRIVATE / "solution.csv", host)
    shutil.copy(package / "metric.py", host / "walkie_metric.py")
    print("participants:", data, "\nhost only (answers!):", host)


def predict_all(pipeline, samples: list[Sample]) -> tuple[list, list[float]]:
    """Plans as JSON text (None if the pipeline failed) and seconds per sample."""
    plans, seconds = [], []
    if hasattr(pipeline, "predict_batch"):
        start = time.perf_counter()
        plans = pipeline.predict_batch(samples)
        seconds = [(time.perf_counter() - start) / len(samples)] * len(samples)
    else:
        for sample in samples:
            start = time.perf_counter()
            try:
                plans.append(pipeline.predict(sample))
            except Exception as error:  # one failing sample must not stop a long run
                print(f"{sample.id}: {type(error).__name__}: {error}")
                plans.append(None)
            seconds.append(time.perf_counter() - start)
    return [p if isinstance(p, str) or p is None else json.dumps(p, ensure_ascii=False) for p in plans], seconds


def cmd_run(args) -> None:
    (REPO / "results").mkdir(exist_ok=True)
    df = read_split(args.split)
    if args.task:
        df = df[df["task"] == args.task]
    if args.limit:
        df = df.sample(min(args.limit, len(df)), random_state=0)
    arenas = load_arenas()
    pipeline = load_pipeline(args.pipeline, **dict(o.split("=", 1) for o in args.option))
    samples = [Sample(r.id, r.task, r.input, arenas[r.arena]) for r in df.itertuples()]
    predicted, seconds = predict_all(pipeline, samples)
    errors = sum(p is None for p in predicted)
    scored = score_table(df, predicted)
    print_report(scored)
    print(f"\nseconds per sample: median {pd.Series(seconds).median():.3f}, no answer: {errors}")

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = Path(args.out or REPO / "results" / f"{stamp}-{pipeline.name.replace('/', '_').replace(':', '-')}")
    out.mkdir(parents=True, exist_ok=True)
    scored.assign(predicted=predicted, seconds=seconds).to_csv(out / "rows.csv", index=False)
    summary = {"pipeline": pipeline.name, "split": args.split, "rows": len(df), "no_answer": errors,
               "median_seconds": float(pd.Series(seconds).median()),
               **scored[["score", "exact", "step_f1", "valid", "schema_ok"]].mean().round(4).to_dict()}
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("saved:", out)


def cmd_score(args) -> None:
    df = read_split(args.split)
    submission = pd.read_csv(args.submission).set_index("id")["plan"]
    print_report(score_table(df, list(submission.reindex(df["id"]))))


def main() -> None:
    parser = argparse.ArgumentParser(prog="walkie-bench", description=__doc__)
    commands = parser.add_subparsers(required=True)

    fetch = commands.add_parser("fetch", help="download the official CommandGenerator at the pinned commit")
    fetch.set_defaults(func=cmd_fetch)

    build = commands.add_parser("build", help="generate the dataset")
    build.add_argument("split", choices=["train", "test", "all"], help="test needs private/")
    build.set_defaults(func=cmd_build)

    bundle = commands.add_parser("bundle", help="collect the files to upload to Kaggle (needs private/)")
    bundle.set_defaults(func=cmd_bundle)

    run = commands.add_parser("run", help="run a pipeline and score it")
    run.add_argument("--pipeline", required=True, help="rule_based, llm, fallback or module:Class")
    run.add_argument("-o", "--option", action="append", default=[], metavar="KEY=VALUE")
    run.add_argument("--split", default="dev", choices=["dev", "train", "test"], help="test needs private/")
    run.add_argument("--task", choices=["gpsr", "finals", "multi"], help="score one task only")
    run.add_argument("--limit", type=int, help="score a random subset")
    run.add_argument("--out", help="output folder (default: results/<time>-<pipeline>)")
    run.set_defaults(func=cmd_run)

    score = commands.add_parser("score", help="score a submission CSV")
    score.add_argument("submission")
    score.add_argument("--split", default="test", choices=["dev", "train", "test"])
    score.set_defaults(func=cmd_score)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
