"""Assemble checksummed forecast extensions in a clean Pages staging directory."""

import gzip, hashlib, json, re, shutil, subprocess, sys, zipfile
from pathlib import Path


def join_chunk(old, data, profile):
    if not profile:
        return old + data
    # Each part has five 49-level fields per step followed by the temperature
    # profiles for all its steps. Keep that layout across hourly extensions.
    a, b = len(old) * 5 // 6, len(data) * 5 // 6
    return old[:a] + data[:b] + old[a:] + data[b:]


def unpack(folder, out, run, target):
    parts = {}
    legacy = folder / "forecast.zip"
    if legacy.exists():
        assert run == "2026121306"
        parts[0] = (42, legacy, (folder / "SHA256SUMS").read_text().split()[0])
    for path in folder.glob("part-*.zip"):
        a, b, sha = re.fullmatch(
            r"part-(\d\d)-(\d\d)-([0-9a-f]{64})\.zip", path.name
        ).groups()
        assert int(a) not in parts
        parts[int(a)] = (int(b), path, sha)
    surface = {}
    profile = None
    after = 0
    older = None
    while after < target:
        end, path, sha = parts[after]
        assert after < end <= target and 30 <= end <= 54
        with path.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == sha
        with zipfile.ZipFile(path) as z:
            for km, minutes, nx, ny in [(1, 20, 145, 180), (5, 60, 261, 341)]:
                prefix = f"{run}/{km}/"
                m = json.loads(z.read(prefix + "manifest.json"))
                count = end * 60 // minutes + 1
                first = after * 60 // minutes + 1 if after else 0
                has_temperature = m.get("temperature", False)
                if profile is None:
                    profile = has_temperature
                assert profile is has_temperature
                stride = 294 if profile else 245
                assert m == dict(
                    **({"temperature": True} if profile else {}),
                    run=run,
                    km=km,
                    minutes=minutes,
                    steps=list(range(count)),
                    size=24,
                    interval=3,
                    nx=nx,
                    ny=ny,
                )
                current = out / f"h{end}" / str(km)
                previous = out / f"h{after}" / str(km)
                chunks = out / "chunks" / str(km)
                current.mkdir(parents=True)
                chunks.mkdir(parents=True, exist_ok=True)

                def read(name, size):
                    data = gzip.decompress(z.read(prefix + name))
                    assert len(data) == size
                    return data

                def merge(name, oldsize, size, dest):
                    old = (
                        gzip.decompress((previous / name).read_bytes())
                        if oldsize
                        else b""
                    )
                    assert len(old) == oldsize
                    data = read(name, size - oldsize)
                    (dest / name).write_bytes(
                        gzip.compress(
                            join_chunk(old, data, profile), compresslevel=3, mtime=0
                        )
                        if old
                        else z.read(prefix + name)
                    )

                read("grid.bin", 12 * nx * ny)
                (current / "grid.bin").write_bytes(z.read(prefix + "grid.bin"))
                if after:
                    assert (previous / "grid.bin").read_bytes() == (
                        current / "grid.bin"
                    ).read_bytes() or gzip.decompress(
                        (previous / "grid.bin").read_bytes()
                    ) == gzip.decompress((current / "grid.bin").read_bytes())
                for y in range(0, ny, 24):
                    for x in range(0, nx, 24):
                        n = min(24, nx - x) * min(24, ny - y)
                        key = f"-{x}_{y}.bin"
                        series = surface.setdefault((km, key), bytearray())
                        assert len(series) == 40 * n * first
                        series.extend(read("s" + key, 40 * n * (count - first)))
                        if end == target or parts[end][0] == target:
                            (current / ("s" + key)).write_bytes(
                                gzip.compress(series, compresslevel=3, mtime=0)
                            )
                        for k in range(first // 3 * 3, count, 3):
                            length = min(3, count - k)
                            merge(
                                str(k // 3) + key,
                                stride * n * max(0, first - k),
                                stride * n * length,
                                chunks if length == 3 else current,
                            )
                (current / "manifest.json").write_text(
                    json.dumps(dict(m, rolling=True))
                )
        # Only retain the two most recent surface snapshots. Completed volumes
        # remain shared by every horizon of this run.
        if older:
            shutil.rmtree(out / f"h{older}")
        older, after = after, end


def build(run, end):
    assert re.fullmatch(r"\d{10}", run) and 30 <= end <= 54
    folder = Path("downloads") / run
    subprocess.run(
        ["gh", "release", "download", "lwv-" + run, "-D", str(folder)], check=True
    )
    unpack(folder, Path("site") / run, run, end)


def main(run, hours, prev, prevhours):
    end = int(hours)
    site = Path("site")
    build(run, end)
    index = dict(run=run, hours=end, previous=None)

    def size():
        return sum(p.stat().st_size for p in site.rglob("*") if p.is_file())

    if prev and prev < run and prev != "2026121218":
        build(prev, int(prevhours))
        if size() < 970000000:
            index.update(previous=prev, previousHours=int(prevhours))
        else:
            shutil.rmtree(site / prev)
    assert size() < 970000000
    (site / "latest.json").write_text(json.dumps(index))
    print(index, size())


if __name__ == "__main__":
    main(*sys.argv[1:])
