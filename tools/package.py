"""Build the App Forge release from committed skill files only."""
import hashlib
import io
import subprocess
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist"
SOURCES = ("SKILL.md", "assets", "references", "scripts")


def main():
    source = subprocess.check_output(
        ["git", "archive", "--format=tar", "HEAD", "--", *SOURCES], cwd=ROOT
    )
    OUTPUT.mkdir(exist_ok=True)
    package = OUTPUT / "app-forge.skill"
    files = {}
    with tarfile.open(fileobj=io.BytesIO(source), mode="r:") as tar:
        for item in tar:
            if item.isdir():
                continue
            path = PurePosixPath(item.name)
            if (not item.isfile() or path.is_absolute() or "\\" in item.name
                    or path.parts[0] not in SOURCES or any(p.startswith(".") for p in path.parts)):
                raise ValueError(f"Unexpected archive entry: {item.name}")
            files["app-forge/" + item.name] = (tar.extractfile(item).read(), item.mode & 0o111)

    if not files["app-forge/SKILL.md"][0].startswith(b"---\nname: app-forge\n"):
        raise ValueError("Invalid skill name or front matter")
    with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, (data, executable) in sorted(files.items()):
            # Fixed timestamps and Unix permissions keep local paths and dates out.
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(package) as archive:
        if archive.testzip() or len(archive.namelist()) != len(files):
            raise ValueError("Incomplete or damaged package")
        for name, (data, _) in files.items():
            if archive.read(name) != data:
                raise ValueError(f"Content mismatch: {name}")
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    (OUTPUT / "SHA256SUMS").write_bytes(f"{digest}  {package.name}\n".encode("ascii"))
    print(f"{package.name} • {len(files)} files • SHA-256 {digest}")


if __name__ == "__main__":
    main()
