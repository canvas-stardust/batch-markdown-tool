"""Export dependency versions and installed license files for a PyInstaller build."""

from __future__ import annotations

import argparse
import ast
import filecmp
import importlib.metadata as metadata
import re
import shutil
import sys
from datetime import date
from pathlib import Path


LICENSE_NAME = re.compile(r"^(license|licence|copying|notice|authors)(\..*)?$", re.IGNORECASE)
LICENSE_TEXT_SUFFIXES = {"", ".html", ".ijg", ".md", ".rst", ".terms", ".txt"}


def site_package_roots(analysis_toc: Path) -> set[str]:
    data = ast.literal_eval(analysis_toc.read_text(encoding="utf-8"))
    pending = [data]
    roots: set[str] = set()
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            pending.extend(value.items())
        elif isinstance(value, (list, tuple, set)):
            pending.extend(value)
        elif isinstance(value, str) and "site-packages" in value.casefold():
            relative = re.split(r"site-packages[\\/]", value, flags=re.IGNORECASE)[-1]
            roots.add(re.split(r"[\\/.]", relative)[0])
    return roots


def distributions_for_roots(roots: set[str]) -> list[metadata.Distribution]:
    package_map = metadata.packages_distributions()
    names: set[str] = set()
    for root in roots:
        names.update(package_map.get(root, ()))
    return [metadata.distribution(name) for name in sorted(names, key=str.casefold)]


def license_label(dist: metadata.Distribution) -> str:
    info = dist.metadata
    expression = info.get("License-Expression")
    if expression:
        return expression.strip()
    value = (info.get("License") or "").strip()
    if value and len(value) <= 160 and "\n" not in value:
        return value
    classifiers = [
        item.removeprefix("License :: ")
        for item in info.get_all("Classifier", ())
        if item.startswith("License :: ")
    ]
    return "; ".join(classifiers) if classifiers else "See bundled license files"


def project_url(dist: metadata.Distribution) -> str:
    for item in dist.metadata.get_all("Project-URL", ()):
        if "," in item:
            label, url = item.split(",", 1)
            if label.strip().casefold() in {"source", "repository", "homepage", "documentation"}:
                return url.strip()
    return (dist.metadata.get("Home-page") or "").strip()


def export_license_files(dist: metadata.Distribution, destination: Path) -> int:
    copied = 0
    distribution_dir = destination / re.sub(r"[^A-Za-z0-9_.-]+", "-", dist.metadata["Name"])
    for entry in dist.files or ():
        entry_path = Path(entry)
        license_directory_index = next(
            (
                index
                for index, part in enumerate(entry_path.parts[:-1])
                if part.casefold() in {"license", "licenses", "licence", "licences"}
            ),
            None,
        )
        is_named_license = LICENSE_NAME.match(entry_path.name) is not None
        is_license_directory_text = (
            license_directory_index is not None
            and entry_path.suffix.casefold() in LICENSE_TEXT_SUFFIXES
        )
        if not is_named_license and not is_license_directory_text:
            continue
        source = Path(dist.locate_file(entry))
        if not source.is_file():
            continue
        if license_directory_index is None:
            relative_target = Path(entry_path.name)
        else:
            relative_target = Path(*entry_path.parts[license_directory_index + 1 :])
        target = distribution_dir / relative_target
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if filecmp.cmp(source, target, shallow=False):
                copied += 1
                continue
            target = target.with_name(f"{entry_path.parent.name}_{entry_path.name}")
            if target.exists() and filecmp.cmp(source, target, shallow=False):
                copied += 1
                continue
        shutil.copy2(source, target)
        copied += 1
    if copied == 0:
        distribution_dir.mkdir(parents=True, exist_ok=True)
        (distribution_dir / "LICENSE_METADATA.txt").write_text(
            f"Name: {dist.metadata['Name']}\n"
            f"Version: {dist.version}\n"
            f"Declared license: {license_label(dist)}\n"
            f"Project: {project_url(dist) or 'See package metadata or upstream project'}\n",
            encoding="utf-8",
        )
    return copied


def copy_runtime_license(source: Path | None, destination: Path, name: str) -> None:
    if source and source.is_file():
        target = destination / name
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target / source.name)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--analysis-toc", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--python-license", type=Path)
    parser.add_argument("--tcl-tk-license", type=Path)
    arguments = parser.parse_args()

    output_root = arguments.output_root.resolve()
    licenses_dir = output_root / "THIRD_PARTY_LICENSES"
    licenses_dir.mkdir(parents=True, exist_ok=True)

    distributions = distributions_for_roots(site_package_roots(arguments.analysis_toc))
    rows: list[tuple[str, str, str, str]] = []
    for dist in distributions:
        export_license_files(dist, licenses_dir)
        rows.append((dist.metadata["Name"], dist.version, license_label(dist), project_url(dist)))

    copy_runtime_license(arguments.python_license, licenses_dir, "CPython")
    copy_runtime_license(arguments.tcl_tk_license, licenses_dir, "Tcl-Tk")

    lines = [
        "# Third-Party Dependencies",
        "",
        f"> Generated on {date.today().isoformat()} from the PyInstaller analysis table using Python {sys.version.split()[0]}.",
        "> Package metadata is informational; the complete bundled license texts control where available.",
        "",
        "| Package | Version | Declared license | Upstream |",
        "|---|---:|---|---|",
    ]
    for name, version, license_name, url in rows:
        link = f"[source]({url})" if url else "See package metadata"
        safe_license = license_name.replace("|", "\\|")
        lines.append(f"| {name} | {version} | {safe_license} | {link} |")
    lines.extend(
        [
            "",
            "The Windows bundle also contains the CPython runtime and Tcl/Tk. Their license texts are included in `THIRD_PARTY_LICENSES/`.",
            "",
        ]
    )
    (output_root / "THIRD_PARTY_DEPENDENCIES.md").write_text("\n".join(lines), encoding="utf-8")
    (output_root / "requirements-lock.txt").write_text(
        "\n".join(f"{dist.metadata['Name']}=={dist.version}" for dist in distributions) + "\n",
        encoding="utf-8",
    )
    print(f"Exported {len(distributions)} distributions to {output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
