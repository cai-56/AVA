"""Check all ZIP members against a fresh checkout, without extracting the archive."""

import hashlib
import sys
from pathlib import Path
from zipfile import ZipFile


def check(repo, site):
    case = repo / "examples/industry-cases/paper-citation-audit"
    files = {path.relative_to(case).as_posix(): path for path in case.rglob("*") if path.is_file()}
    if len(files) != 28 or "LICENSE" in files:
        raise ValueError("Review the changed list of files before distributing this case")
    files["LICENSE"] = repo / "LICENSE"
    expected = {"paper-citation-audit/" + name: path for name, path in files.items()}
    archive = site / "paper-citation-audit-676a7f2.zip"
    research = site / "paper-citation-audit-6df760d.zip"
    if hashlib.sha256(research.read_bytes()).hexdigest() != "de2372497a5be0fe7d470eb346061ccee840a42779238288e694062ab982baa8":
        raise ValueError("Research snapshot changed")
    with ZipFile(archive) as bundle:
        if sorted(bundle.namelist()) != sorted(expected):
            raise ValueError("Missing, extra or duplicate ZIP member")
        for name, path in expected.items():
            if bundle.read(name) != path.read_bytes():
                raise ValueError(f"Unmatched content in {name}")
    if (site / "demo.html").read_bytes() != files["agent-benchmark/demo.html"].read_bytes():
        raise ValueError("The published heatmap differs from the submitted demo")
    if (site / "aggregate.sql").read_bytes() != files["queries/07-task-aggregation.sql"].read_bytes():
        raise ValueError("The downloaded aggregation query differs from the submission")
    print(f"{len(files)} files matched the checkout. SHA-256 {hashlib.sha256(archive.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
