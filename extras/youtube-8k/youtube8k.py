"""Turn YouTube VR's optional 8K mode on or off on your Steam Frame.

    youtube8k.py on        everything at once: the 8K patch, a YouTube update, the 8K video codec
    youtube8k.py off       back to the normal setup (normal codec, patches off, YouTube updated)
    youtube8k.py status    which video codec the Frame has

    youtube8k.py codec-on   only the 8K video codec (the patch already on)
    youtube8k.py codec-off  only FramePort's normal video codec

Run it from this folder with FramePort's Python environment:

    uv run --project ../../frameport python youtube8k.py on

YouTube VR must already be in FramePort's library and installed on the Frame (see the main README). This script
closes YouTube on the Frame before it changes anything. It uses FramePort's saved Frame connection.

Changing the codec also sets aside YouTube's saved codec check (files/media/shared/media.pb). YouTube keeps what it
found at its first check and would otherwise not offer 8K (or 4K) after a codec change. It writes a new one at its
next start; the old one is moved, not deleted.
"""
import base64
import hashlib
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from frameport.cli import _target
from frameport.core.paths import artifacts_dir

HERE = Path(__file__).resolve().parent
CODEC_LINK = ".local/share/frameport/video-codec/current"
YOUTUBE = "com.google.android.apps.youtube.vr.oculus"
MEDIA_CHECK = f"Applications/quest-frame/{YOUTUBE}/lepton-data/internal/{YOUTUBE}/files/media/shared/media.pb"
PATCHES_8K = ("frame.youtube_8k_list",)
OLD_PATCHES = ("device.build_identity",)  # turned on by earlier versions; 8K doesn't need it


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
    return (f"{'the 8K video codec' if experimental else 'the normal FramePort video codec'} "
            f"(revision {status.get('revision')}, {status['digest'][:12]})"
            + (", switched off in FramePort's settings" if status.get("disabled") else ""))


def frameport(*args: str) -> None:
    """Run a FramePort command in this Python environment; stop on failure."""
    print("frameport " + " ".join(args), flush=True)
    code = subprocess.call([sys.executable, "-c", "from frameport.cli import main; main()", *args])
    if code:
        sys.exit(f"frameport {args[0]} failed (exit code {code})")


def close_youtube(frame) -> None:
    frame.agent("stop", ensure=False, package=YOUTUBE)


def put_codec(frame, eight_k: bool) -> None:
    directory = HERE / "codec" if eight_k else artifacts_dir() / "hevc"
    digest, encoded = bundle(directory)
    # Both builds carry the same revision, and the Frame keeps an installed codec of the same or a newer revision.
    # Unlink the active one first so this one is taken; its files stay until FramePort's next cleanup.
    frame.run(f'rm -f "$HOME/{CODEC_LINK}"')
    result = frame.agent("install_video_codec", ensure=False, digest=digest, bundle=encoded)
    if result.get("digest") != digest:
        sys.exit(f"the Frame did not take the codec: {result}")
    frame.run(f'f="$HOME/{MEDIA_CHECK}"; [ ! -e "$f" ] || mv "$f" "$f.before-codec-change-$(date +%Y%m%d%H%M%S)"')


def main() -> None:
    command = sys.argv[1] if len(sys.argv) == 2 else ""
    commands = ("on", "off", "status", "codec-on", "codec-off")
    if command not in commands:
        sys.exit(__doc__)
    frame = _target(None).connect().frame
    if command != "status":
        close_youtube(frame)
    if command in ("on", "off"):
        flag = "--enable" if command == "on" else "--disable"
        patches = PATCHES_8K + OLD_PATCHES if command == "off" else PATCHES_8K
        frameport("recipe", YOUTUBE, *[arg for patch in patches for arg in (flag, patch)])
        frameport("install", YOUTUBE)
        close_youtube(frame)  # the install may have started it
    if command != "status":
        put_codec(frame, command in ("on", "codec-on"))
    print(describe(frame.agent("video_codec_status", ensure=False)))
    if command == "on":
        print("8K is on. Start YouTube VR on the Frame; 8K videos offer 4320p in the quality menu.")
    elif command == "off":
        print("8K is off. YouTube VR is back to the normal setup (up to 4K60).")


if __name__ == "__main__":
    main()
