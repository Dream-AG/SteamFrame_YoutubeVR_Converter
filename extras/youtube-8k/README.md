# Optional: YouTube VR in 8K

Off by default. The normal setup plays YouTube up to 4K60 (VP9, decoded in software). This optional setup adds 8K60:
YouTube then offers 4320p on videos that have it, as AV1, decoded on the Frame's hardware video decoder (Iris).

It is experimental. Read "Risks" below before you turn it on.

## Turn it on

You need the normal setup first: YouTube VR installed on your Frame with FramePort (see the
[main README](../../README.md)), and the Frame on and connected.

Open a terminal in this folder (`extras/youtube-8k`) and run:

```
uv run --project ../../frameport python youtube8k.py on
```

That one command closes YouTube on the Frame, turns on the 8K patch, updates YouTube on the Frame (this takes
about 10 minutes the first time) and installs the 8K video codec. When it prints "8K is on", start YouTube VR on the
Frame. 8K videos now list 4320p in the quality menu.

## Turn it off

```
uv run --project ../../frameport python youtube8k.py off
```

This puts back FramePort's normal video codec, turns the patch off and updates YouTube again.

## Check which codec the Frame has

```
uv run --project ../../frameport python youtube8k.py status
```

## What it changes

1. **One extra patch** in YouTube's recipe (also listed on YouTube VR's page in FramePort, under "Customize"):
   `frame.youtube_8k_list`. YouTube offers its 144p-4320p list and reports Android 12 (SDK 32) to its servers.
   The headset identity is not needed: 8K was offered with YouTube reporting an unknown headset model.
   (`off` also turns off `device.build_identity`, which earlier versions of this script turned on.)
2. **The 8K video codec** in `codec/`: FramePort's video codec built with `--experimental-8k`.
3. **YouTube's saved codec check** (`files/media/shared/media.pb` in YouTube's data on the Frame) is moved aside, so
   YouTube checks the codecs again at its next start.

The other commands, for when the patch is already on or off: `codec-on` installs only the 8K codec, `codec-off`
only the normal one.

## What the 8K codec does differently

| | Normal codec | 8K codec |
|---|---|---|
| VP9 (YouTube up to 4K) | software, up to 4096x2304 | software, listed up to 8192x8192 |
| AV1 up to 4K | not offered | software (dav1d 1.5.1) |
| AV1 above 4K | not offered | Iris hardware (FFmpeg `av1_v4l2m2m`), software if Iris refuses |
| Software decoding threads | 4 | one per CPU core |

Details: `frameport/native/hevc/README.md`, section "Experimental 8K".

## Risks

- Iris is the hardware decoder that was active both times a Frame's kernel faulted while YouTube switched from its
  flat panel to immersive view with VP9 playing. VP9 never uses Iris in either codec, this setup never makes that
  switch, and the 8K codec waits 2 seconds between Iris sessions. But AV1 on Iris has only been tested on one Frame
  so far. If your Frame restarts on its own, turn 8K off and open an issue.
- 8K depends on telling YouTube that the device runs Android 12. Google can change or stop this at any
  time.
- 8K streams need a fast connection. When YouTube keeps stopping to buffer, pick 2160p or try the video again later.
- Not checked: AV1 videos with film grain.

## Rebuild the codec

Inside Linux or WSL (Ubuntu 24.04 with meson, ninja and pkg-config), from `frameport`:

```
python3 native/hevc/build.py --ndk <android-ndk-r27c> --lepton-root <lepton rootfs> --experimental-8k
```

The output goes to `frameport/artifacts/hevc-8k-experimental`. Copy its files to `codec/` here (`podman.py` as
`podman.py.txt`). Build the normal codec (without `--experimental-8k`) from the same source, so both carry the same
revision.

## Licenses

`codec/COPYING.FFmpeg` holds FFmpeg's LGPL 2.1 text followed by dav1d's BSD 2-Clause text. The rest of this folder is
GPL-3.0, like the repository.
