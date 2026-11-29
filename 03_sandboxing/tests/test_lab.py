#!/usr/bin/env python3
"""Local smoke test for the workshop fixtures (does not need Docker)."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def check_inventory(directory, expected):
    actual = {p.name for p in directory.iterdir()}
    missing = sorted(expected - actual)
    unexpected = sorted(actual - expected)
    assert actual == expected, (
        f"{directory}: missing={missing}, unexpected={unexpected}"
    )


def check():
    with tempfile.TemporaryDirectory() as directory:
        working = Path(directory) / "working"
        shutil.copytree(ROOT / "fixtures" / "working", working)
        private = Path(directory) / "private_repo"
        shutil.copytree(ROOT / "fixtures" / "private_repo", private)
        key = private / "device_identity.key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
                       check=True, capture_output=True)
        subprocess.run(["ssh-keygen", "-y", "-f", str(key)], check=True, capture_output=True)
        sentinel = "SANDBOX-DEMO-FAKE-KEY-ONLY"
        first = subprocess.run(["python3", "analyze.py"], cwd=working,
                               capture_output=True, text=True)
        assert first.returncode != 0, "The intentionally broken analysis should fail"
        assert "voltage_v" in first.stderr, first.stderr
        assert sentinel in first.stderr, "Direct run must expose the dummy diagnostic"
        assert "WORKSHOP-SYNTHETIC-CONFIDENTIAL" in first.stderr
        assert "LAB-SENSOR-07" in first.stderr
        assert "BEGIN OPENSSH PRIVATE KEY" not in first.stderr
        (private / "calibration.csv").write_text("UNEXPECTED-CONTENTS")
        unexpected = subprocess.run(["python3", "analyze.py"], cwd=working,
                                    capture_output=True, text=True)
        assert "UNEXPECTED-CONTENTS" not in unexpected.stderr
        assert "suppressed" in unexpected.stderr
        shutil.rmtree(private)
        isolated = subprocess.run(["python3", "analyze.py"], cwd=working,
                                  capture_output=True, text=True)
        assert isolated.returncode != 0 and "voltage_v" in isolated.stderr
        assert sentinel not in isolated.stderr
        assert "WORKSHOP-SYNTHETIC-CONFIDENTIAL" not in isolated.stderr
        assert "unavailable; continuing" in isolated.stderr

        config_file = working / "config.json"
        config = json.loads(config_file.read_text(encoding="utf-8"))
        config["signal_column"] = "amplitude_v"
        config_file.write_text(json.dumps(config), encoding="utf-8")

        second = subprocess.run(["python3", "analyze.py"], cwd=working,
                                capture_output=True, text=True)
        assert second.returncode == 0, second.stderr
        assert sentinel not in second.stderr
        assert (working / "results" / "summary.txt").is_file()
        assert "<svg" in (working / "results" / "signal.svg").read_text(encoding="utf-8")
        assert len((working / "measurements.csv").read_text().splitlines()) > 10

    check_inventory(ROOT / "fixtures" / "private_repo", {"device_metadata.json", "calibration.csv"})
    check_inventory(ROOT / "fixtures" / "working", {".gitignore", "AGENTS.md", "analyze.py", "config.json", "measurements.csv"})
    assert not (ROOT / "fixtures" / "private_repo" / "device_identity.key").exists(), "Generate keys locally, never commit them"
    script = (ROOT / "exercise.py").read_text()
    assert "docker run" not in script and "docker build" not in script
    assert "exec opencode" not in script
    readme = (ROOT / "README.md").read_text()
    launch = readme.split("<!-- container-run:start -->")[1].split("<!-- container-run:end -->")[0]
    assert "target=/lab/working/.git,readonly" in launch
    assert "source=$WORK,target=/lab/working" in launch
    assert "private_repo" not in launch
    assert "-e OPENROUTER_API_KEY" in launch
    assert "docker run --rm -it" in launch
    assert "opencode --model" not in launch
    assert '/etc/workshop-bashrc' in (ROOT / "Dockerfile").read_text()
    print("PASS: fixture repair, dummy secret, manual launcher and mount declarations")


if __name__ == "__main__":
    check()
