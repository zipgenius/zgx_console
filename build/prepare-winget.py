"""Prepare WinGet manifests without submitting. Requires Python 3.9+ and PyYAML.
Run from a winget-pkgs checkout: python prepare-winget.py v10.0.3.271
On Windows run winget validate --manifest <printed directory> before submission.
"""
import argparse
import json
import re
from pathlib import Path
from urllib.request import urlopen

import yaml

REPO = "zipgenius/zgx_console"
HOME = "https://github.com/" + REPO
ID = "TheZipGeniusTeam.ZipGeniusXConsole"
SCHEMA = "1.10.0"


def prepare(release):
    if release["draft"] or release["prerelease"]:
        raise ValueError("A published stable release is required")
    assets = {a["name"]: a for a in release["assets"]}
    versions = [m[1] for name in assets if
                (m := re.fullmatch(r"zg-console-(\d+\.\d+\.\d+\.\d+)-win-x64\.msi", name))]
    if len(versions) != 1:
        raise ValueError("Expected one machine MSI version")
    version = versions[0]
    tag = release["tag_name"]
    if tag not in ("v" + version, "v" + version.rsplit(".", 1)[0]):
        raise ValueError("Release tag and installer version disagree")

    def installer(arch, suffix):
        name = f"zg-console-{version}-win-{arch}{suffix}"
        asset = assets[name]
        url = f"{HOME}/releases/download/{tag}/{name}"
        digest = asset.get("digest") or ""
        if (asset["browser_download_url"] != url or asset["state"] != "uploaded"
                or not re.fullmatch("sha256:[a-fA-F0-9]{64}", digest)):
            raise ValueError("Missing or invalid public asset metadata for " + name)
        return dict(Architecture=arch, InstallerUrl=url, InstallerSha256=digest[7:].upper())

    installers = []
    for scope, suffix, title in [
        ("machine", ".msi", "ZipGenius X Console"),
        ("user", "-user.msi", "ZipGenius X Console (Current user)"),
    ]:
        installers.append(dict(**installer("x64", suffix), InstallerType="wix", Scope=scope,
                               AppsAndFeaturesEntries=[dict(DisplayName=title, Publisher="The ZipGenius Team")]))
    installers.append(dict(**installer("arm64", ".zip"), InstallerType="zip",
                           NestedInstallerType="portable", NestedInstallerFiles=[
                               dict(RelativeFilePath=f"zg-console-{version}-win-arm64/zg.exe",
                                    PortableCommandAlias="zg")]))
    manifests = {
        "version": ("", dict(DefaultLocale="en-US")),
        "defaultLocale": (".locale.en-US", dict(
            PackageLocale="en-US", Publisher="The ZipGenius Team", PublisherUrl=HOME,
            PublisherSupportUrl=HOME + "/issues", PackageName="ZipGenius X Console",
            PackageUrl=HOME, License="GPL-3.0-only",
            ShortDescription="Create, inspect and extract archives from the command line.",
            Tags=["archive", "cli", "compression", "zip"], ReleaseNotesUrl=HOME + "/releases/tag/" + tag)),
        "installer": (".installer", dict(Commands=["zg"], Installers=installers)),
    }
    folder = Path("manifests", "t", *ID.split("."), version)
    folder.mkdir(parents=True, exist_ok=False)
    for kind, (suffix, fields) in manifests.items():
        doc = dict(PackageIdentifier=ID, PackageVersion=version, **fields,
                   ManifestType=kind, ManifestVersion=SCHEMA)
        schema = f"https://aka.ms/winget-manifest.{kind}.{SCHEMA}.schema.json"
        (folder / f"{ID}{suffix}.yaml").write_text(
            "# yaml-language-server: $schema=" + schema + "\n\n" +
            yaml.safe_dump(doc, sort_keys=False, width=200), encoding="utf-8")
    print(folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    tag = parser.parse_args().tag
    if not re.fullmatch(r"v\d+\.\d+\.\d+(?:\.\d+)?", tag):
        parser.error("Expected vMajor.Minor.Patch[.Build]")
    with urlopen(f"https://api.github.com/repos/{REPO}/releases/tags/{tag}", timeout=30) as response:
        prepare(json.load(response))
