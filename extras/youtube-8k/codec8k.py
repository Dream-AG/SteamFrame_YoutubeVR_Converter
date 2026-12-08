"""Put the experimental 8K video codec on your Steam Frame, or put FramePort's normal codec back.

    codec8k.py install    the experimental 8K codec in ./codec (AV1 up to 8K, VP9 listed up to 8K)
    codec8k.py restore    FramePort's normal codec (artifacts/hevc)
    codec8k.py status     which codec the Frame has

install and restore also set aside YouTube VR's saved codec check (files/media/shared/media.pb), which YouTube
otherwise keeps: it only offers what it found when it first checked (no 8K or 4K after a codec change).

Close the game (YouTube) first: a running container keeps the codec it started with.
Run it with FramePort's Python environment (the same one `frameport` runs in). It uses
FramePort's saved Frame and SSH key, and the agent's own verified install step.
"""
import base64
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

from frameport.cli import _target
from frameport.core.paths import artifacts_dir

HERE = Path(__file__).resolve().parent
CODEC_LINK = ".local/share/frameport/video-codec/current"
YOUTUBE = "com.google.android.apps.youtube.vr.oculus"
MEDIA_CHECK = f"Applications/quest-frame/{YOUTUBE}/lepton-data/internal/{YOUTUBE}/files/media/shared/media.pb"


def bundle(directory: Path) -> tuple[str, str]:
    """(manifest digest, base64 zip) in the form the agent's install_video_codec verifies."""
    raw = (directory / "manifest.json").read_bytes()
    manifest = json.loads(raw)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", raw)
        for name, expected in manifest["files"].items():
            content = (directory / (name + ".txt" if name == "podman.py" else name)).read_bytes()
            if hashlib.sha256(content).hexdigest() != expected:
                sys.exit(f"{directory}: {name} doesn't match its manifest")
            archive.writestr(name, content)
    return hashlib.sha256(raw).hexdigest(), base64.b64encode(data.getvalue()).decode("ascii")


def describe(status: dict) -> str:
    if not status.get("digest"):
        return "no FramePort codec (Android's stock decoders)"
    experimental = status["digest"] == bundle(HERE / "codec")[0]
    return (f"{'the experimental 8K codec' if experimental else 'FramePort codec'} "
            f"(revision {status.get('revision')}, {status['digest'][:12]})"
            + (", switched off in FramePort's settings" if status.get("disabled") else ""))


def main() -> None:
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    if command not in ("install", "restore", "status"):
        sys.exit(__doc__)
    frame = _target(None).connect().frame
    if command != "status":
        directory = HERE / "codec" if command == "install" else artifacts_dir() / "hevc"
        digest, encoded = bundle(directory)
        # Both builds can carry the same revision, and the agent keeps an installed codec of the same or a newer
        # revision. Unlink the active one first so this install is taken; its files stay until the next prune.
        frame.run(f'rm -f "$HOME/{CODEC_LINK}"')
        result = frame.agent("install_video_codec", ensure=False, digest=digest, bundle=encoded)
        if result.get("digest") != digest:
            sys.exit(f"the Frame did not take it: {result}")
        # moved, not deleted: YouTube writes a new one at its next start
        frame.run(f'f="$HOME/{MEDIA_CHECK}"; [ ! -e "$f" ] || mv "$f" "$f.before-{command}-$(date +%Y%m%d%H%M%S)"')
    print(describe(frame.agent("video_codec_status", ensure=False)))


if __name__ == "__main__":
    main()
