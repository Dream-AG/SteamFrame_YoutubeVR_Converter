# Optional: YouTube VR in 8K

Off by default. The normal setup plays YouTube up to 4K60 (VP9, decoded in software). This optional setup plays up
to 8K60: AV1 above 4K is decoded on the Frame's hardware decoder (Iris).

Read "Risks" below before turning it on.

## The three parts

1. **The 8K video codec** in `codec/`: FramePort's video codec built with `--experimental-8k`.
2. **Two extra patches** in YouTube's recipe. YouTube's servers only offer 8K when both are on:
   - `device.build_identity` with model `quest3`: YouTube's Java code sees a Quest 3 instead of Lepton.
   - `frame.youtube_8k_list`: YouTube offers its 144p-4320p list and reports Android 12 (SDK 32) to its servers.
3. **Clearing YouTube's saved codec check** (`files/media/shared/media.pb`), so YouTube checks the codecs again.
   `codec8k.py` does this.

## Turn it on

Install YouTube VR the normal way first (see the main README). Close YouTube on the Frame. Then, from this folder:

```
uv run --project ../../frameport frameport recipe com.google.android.apps.youtube.vr.oculus --enable device.build_identity --enable frame.youtube_8k_list
uv run --project ../../frameport frameport install com.google.android.apps.youtube.vr.oculus
uv run --project ../../frameport python codec8k.py install
```

In the FramePort window you can do the first two steps instead: YouTube VR's page, "Customize", turn on
"Report a Quest headset as the Android device" (Quest 3 is its default) and "YouTube VR: offer the 8K quality
list", then "Update on Frame".

Check which codec the Frame has:

```
uv run --project ../../frameport python codec8k.py status
```

## Turn it off

```
uv run --project ../../frameport python codec8k.py restore
uv run --project ../../frameport frameport recipe com.google.android.apps.youtube.vr.oculus --reset
uv run --project ../../frameport frameport install com.google.android.apps.youtube.vr.oculus
```

Both codecs carry the same revision, so FramePort keeps whichever one is installed until you run `restore`.

## What the codec does differently

| | Normal codec | 8K codec |
|---|---|---|
| VP9 (YouTube up to 4K) | software, up to 4096x2304 | software, listed up to 8192x8192 |
| AV1 up to 4K | not offered | software (dav1d 1.5.1) |
| AV1 above 4K | not offered | Iris hardware (FFmpeg `av1_v4l2m2m`) |
| Software decoding threads | 4 | one per CPU core |

Details are in `frameport/native/hevc/README.md` ("Experimental 8K").

## Risks

- Iris is the hardware decoder that was active both times the Frame's kernel faulted while YouTube switched from its
  flat panel to immersive view with VP9 playing. VP9 never uses Iris in either build, and the 8K codec waits 2 seconds
  between Iris sessions, but AV1 on Iris has only been used on a small number of devices.
- 8K depends on telling YouTube that the device is a Quest 3 on Android 12. Google can change or block this at any
  time.
- Not checked: AV1 videos with film grain.

## Rebuild the codec

Inside Linux or WSL (Ubuntu 24.04 with meson, ninja and pkg-config), from `frameport`:

```
python3 native/hevc/build.py --ndk <android-ndk-r27c> --lepton-root <lepton rootfs> --experimental-8k
```

The output goes to `frameport/artifacts/hevc-8k-experimental`. Copy its files to `codec/` here (`podman.py` as
`podman.py.txt`).

## Licenses

`codec/COPYING.FFmpeg` holds FFmpeg's LGPL 2.1 text followed by dav1d's BSD 2-Clause text. The rest of this folder is
GPL-3.0, like the repository.
