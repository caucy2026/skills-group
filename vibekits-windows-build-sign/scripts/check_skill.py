"""Offline documentation checks and single-batch receipt consistency. No signing."""
import argparse
import copy
import json
from pathlib import Path, PureWindowsPath
import re
import sys

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE.parents[2] if BASE.parent.name == "skills" and BASE.parents[1].name == "docs" else Path.cwd().resolve()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def file_key(name):
    require(isinstance(name, str), "invalid path")
    path = PureWindowsPath(name)
    require(path.is_absolute() and len(path.parts) >= 3 and
            path.parts[0].lower() == "d:\\" and path.parts[1].lower() == "kemi-test"
            and all(p not in (".", "..") and ":" not in p and p.rstrip(" .") == p
                    for p in path.parts[2:]), "path outside signing workspace")
    return str(path).casefold()


def check_batch(expected, report):
    session = expected["expectedSession"]
    thumb = expected["thumbprint"]
    require(type(session) is int and session > 0 and
            type(report["SessionId"]) is int and report["SessionId"] == session, "wrong session")
    require(re.fullmatch("[0-9a-fA-F]{40}", thumb) and
            report["ExpectedSignerThumbprint"].upper() == thumb.upper(), "wrong signer")
    paths = expected["paths"]
    require(isinstance(paths, list) and paths, "empty batch")
    keys = {file_key(p) for p in paths}
    n = len(keys)
    rows = report["Files"]
    require(report["Mode"] == "Sign" and len(paths) == n and isinstance(rows, list)
            and len(rows) == n and all(type(report[k]) is int and report[k] == n
                                      for k in ("FileCount", "ValidCount")), "batch mismatch")
    require({file_key(row["Path"]) for row in rows} == keys, "file set mismatch")
    for row in rows:
        require(row["Status"] == "Valid" and row["Valid"] is True and
                row["SignerThumbprint"].upper() == thumb.upper() and
                isinstance(row["TimestampSubject"], str) and row["TimestampSubject"].strip()
                and type(row["SignToolVerifyExitCode"]) is int and row["SignToolVerifyExitCode"] == 0
                and type(row["Bytes"]) is int and row["Bytes"] > 0
                and re.fullmatch("[0-9a-fA-F]{64}", row["Sha256"]), "invalid file evidence")
    return n


def self_test():
    for page in [BASE / "SKILL.md", *(BASE / "references" / f"{x}.md"
                                      for x in ("build", "sign", "acceptance", "independent-build"))]:
        body = page.read_text(encoding="utf-8")
        for link in re.findall(r"\]\(([^)]+)\)", body):
            if link.startswith("https://github.com/caucy2026/vibekits/blob/main/"):
                continue
            target = (page.parent / link).resolve()
            require(BASE in target.parents and target.is_file(), "unresolved " + link)
        for block in re.findall(r"```json\n(.*?)```", body, re.S):
            json.loads(block)
    doc = (BASE / "references/independent-build.md").read_text(encoding="utf-8")
    example = json.loads(re.search(r"```json\n(.*?)```", doc, re.S)[1])
    require(example["job"]["configuredJobMemoryBytes"] == 8 * 1024**3 and
            example["job"]["active"] == 0 and example["exitCode"] == 0, "8 GiB example")
    setup_path = ROOT / "tool/build_windows_setup.ps1"
    if setup_path.is_file():
        setup = (ROOT / "tool/build_windows_setup.ps1").read_text(encoding="utf-8-sig")
        for arg in ("SignedUninstallerPhase", "SignedUninstallerDirectory", "ExpectedUninstallerSha256",
                    "ExpectedRelaySha256", "PreSignManifestPath", "ExpectedSignerThumbprint", "VerifyOnly"):
            require("$" + arg in setup.split("$ErrorActionPreference", 1)[0], "setup contract changed: " + arg)
    else:
        print("Standalone mode: product setup parameters NOT checked.")
    thumb = "A" * 40
    path = r"D:\KEMI-Test\work\sample.exe"
    expected = dict(expectedSession=2, thumbprint=thumb, paths=[path])
    row = dict(Path=path, Valid=True, Status="Valid", SignerThumbprint=thumb,
               TimestampSubject="synthetic only", SignToolVerifyExitCode=0, Bytes=3, Sha256="1"*64)
    sample = dict(SessionId=2, Mode="Sign", ExpectedSignerThumbprint=thumb,
                  FileCount=1, ValidCount=1, Files=[row])
    check_batch(expected, sample)
    cases = [("SessionId", 0), ("FileCount", 2), ("Mode", "Inspect"), ("ValidCount", 0),
             ("TimestampSubject", ""), ("SignerThumbprint", "B"*40), ("SignToolVerifyExitCode", 1),
             ("Path", r"D:\KEMI-Test\..\other.exe"), ("Path", path + ".exe"), ("Sha256", "bad"),
             ("Valid", False), ("Status", "UnknownError")]
    for key, value in cases:
        changed = copy.deepcopy(sample)
        (changed if key in changed else changed["Files"][0])[key] = value
        try:
            check_batch(expected, changed)
        except ValueError:
            continue
        raise ValueError("negative control passed: " + key)
    print("OK: local links, 8 GiB example JSON, 1 synthetic positive, 12 negative controls. No signing.")


def load_file(path):
    require(path.is_file() and path.stat().st_size <= 8 * 1024 * 1024, "missing or oversized file")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if bool(args.expected) != bool(args.report):
        parser.error("use --expected and --report together")
    if args.report:
        count = check_batch(load_file(args.expected), load_file(args.report))
        print(f"Consistent report for {count} files. Signatures and actual bytes NOT verified.")
    else:
        self_test()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, AttributeError, KeyError, OSError) as exc:
        sys.exit("Check failed: " + str(exc))
