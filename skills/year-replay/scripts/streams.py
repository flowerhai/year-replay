"""Bounded, read-only input streams. No extraction or temporary transcripts."""
import bz2
import gzip
import lzma
import os
import re
import shutil
import subprocess
import zlib
from contextlib import contextmanager
from pathlib import Path

try:
    from compression import zstd
except ImportError:
    try:
        from backports import zstd
    except ImportError:
        zstd = None

COMPRESSED = {".gz", ".gzip", ".bz2", ".xz", ".zst", ".zstd"}
TEXT = {".jsonl", ".ndjson", ".json", ".txt", ".md"}
# Preserve reset history. Tombstones are opt-in even when a directory is imported.
ROTATION = re.compile(r"(?i)^(.+\.jsonl)\.(reset|deleted|bak|backup|compact|archived)(?:[.-].*)?$")
NUMBERED = re.compile(r"(?i)^(.+\.jsonl)\.[0-9]+$")


class ArchiveError(Exception):
    pass


class MissingZstd(ArchiveError):
    pass


def identify(path):
    name = path.name
    ext = path.suffix.lower()
    codec = ext if ext in COMPRESSED else ""
    if codec:
        name = name[:-len(codec)]
    marker = ROTATION.match(name)
    numbered = NUMBERED.match(name)
    if marker or numbered:
        name = (marker or numbered)[1]
    return name, codec, bool(marker and marker[2].lower() == "deleted")


def backend():
    if zstd is not None:
        return zstd.__name__
    return "zstd CLI" if shutil.which("zstd") else None


@contextmanager
def _decode(raw, codec):
    if not codec:
        yield raw
        return
    factories = {".gz": gzip.GzipFile, ".gzip": gzip.GzipFile, ".xz": lzma.LZMAFile, ".bz2": bz2.BZ2File}
    if codec in factories:
        stream = (gzip.GzipFile(fileobj=raw, mode="rb") if codec in (".gz", ".gzip")
                  else factories[codec](raw, mode="rb"))
        with stream:
            yield stream
        return
    if zstd is not None:
        try:
            with zstd.open(raw, "rb") as stream:
                yield stream
        except zstd.ZstdError as exc:
            raise ArchiveError() from exc
        return
    program = shutil.which("zstd")
    if not program:
        raise MissingZstd()
    # Never construct a shell command or pass a private path in argv.
    with subprocess.Popen([program, "-qdc"], stdin=raw, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, bufsize=256 * 1024) as process:
        try:
            yield process.stdout
        finally:
            process.stdout.close()
        if process.wait():
            raise ArchiveError()


@contextmanager
def opened(path):
    name, codec, _ = identify(path)
    with path.open("rb") as raw:
        try:
            if codec and os.fstat(raw.fileno()).st_size == 0:
                raise ArchiveError()
            with _decode(raw, codec) as handle:
                yield handle, Path(name).suffix.lower()
                # Reading to EOF verifies trailers even for filtered sessions.
                if codec:
                    while handle.read(256 * 1024):
                        pass
        except (OSError, EOFError, lzma.LZMAError, zlib.error) as exc:
            if codec:
                raise ArchiveError() from exc
            raise
