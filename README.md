# YouTube VR on Steam Frame

Runs the Meta Quest build of YouTube VR (`com.google.android.apps.youtube.vr.oculus`, tested with 1.88.10) on the
Valve Steam Frame. It is built on [FramePort](https://github.com/spoopyghosty0/frameport), which converts Quest apps
for the Frame and runs them in Valve's Lepton (Android) container.

This repository contains no YouTube files. You bring your own copy of the YouTube VR APK; FramePort patches it on
your PC and installs it on your Frame.

## What you get

- YouTube starts directly in its immersive view, with all of its panels: home page, playback bar, side panels,
  dialogs and sign-in.
- Typing: SteamVR's keyboard opens in front of you when you select a text field.
- Your sign-in survives reinstalls.
- Video up to 4K60 (VP9, decoded in software).
- "Go to panel mode" keeps you in immersive view (on a Quest it hands the video to Meta's home screen, which the
  Frame doesn't have).
- The Mixed Reality environment shows the Frame's passthrough camera view around YouTube's panels.

Optional, off by default: 8K60 (AV1 on the Frame's hardware decoder). One command turns it on or off, see
[Optional: 8K](#optional-8k).

## What you need

- A Steam Frame.
- A Windows, macOS or Linux PC on the same network as the Frame (or connected with a USB cable).
- [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/).
- The YouTube VR APK for Meta Quest (`com.google.android.apps.youtube.vr.oculus`). The Daydream/Cardboard build
  (`com.google.android.apps.youtube.vr`) does not work.

## Install

1. Get the code and start FramePort:

   ```
   git clone <this repository's URL>
   cd <repository folder>/frameport
   uv sync
   uv run frameport-gui
   ```

   On first start FramePort downloads the tools it uses (Java, OVRPort, apksigner).

2. Connect the Frame: open **Steam Frame** in FramePort and click **Start setup**, then follow the steps on screen
   (details in [frameport/docs/INSTALL.md](frameport/docs/INSTALL.md#connecting-the-steam-frame)). This is only
   needed once.

3. Add your APK: **Library → Add games → Add an APK…** and pick the YouTube VR APK (or put it in a folder and use
   **Scan a folder…**).

4. Install: open YouTube VR in the library and click **Install**. FramePort picks every patch YouTube needs on its
   own; there is nothing to choose. When it's done, YouTube VR is in your Steam library on the Frame.

The same from the command line, in the `frameport` folder:

```
uv run frameport frame pair
uv run frameport scan <folder with the APK>
uv run frameport install com.google.android.apps.youtube.vr.oculus
```

To update YouTube later, use **Update with a newer APK…** in the game's menu (or `frameport new-version`).

## Optional: 8K

Experimental and off by default. With YouTube VR installed as above, open a terminal in the repository's
`extras/youtube-8k` folder and run:

```
uv run --project ../../frameport python youtube8k.py on
```

It updates YouTube on the Frame with the two 8K patches and installs the 8K video codec (about 10 minutes the first
time). To go back to the normal setup:

```
uv run --project ../../frameport python youtube8k.py off
```

Read [extras/youtube-8k/README.md](extras/youtube-8k/README.md) first: it lists what changes and the risks.

## If something goes wrong

- **YouTube shows an empty home page or asks you to sign in again** after an update: sign in again in YouTube. The
  Frame sometimes clears app keys when an app is replaced.
- **A video keeps stopping to buffer:** that is YouTube waiting for data. Pick a lower quality or try again later.
- **YouTube doesn't start, or your Frame restarts on its own:** on YouTube VR's page in FramePort, click
  **Troubleshoot** and open an issue with the diagnostics it collects.

## How it works

FramePort's catalog entry for YouTube VR
([frameport/catalog/games/com.google.android.apps.youtube.vr.oculus.yaml](frameport/catalog/games/com.google.android.apps.youtube.vr.oculus.yaml))
turns on these patches in addition to FramePort's defaults:

| Patch | What it does |
|---|---|
| `frame.youtube_hybrid_mode` | Lets YouTube's panel enter immersive mode on the Frame's Android identity, keeps "Go to panel mode" in immersive view, and fixes YouTube's video shaders for the Frame's GL driver. |
| `frame.start_activity` | Starts YouTube in its immersive activity. |
| `frame.impress_view_display_size` | Makes YouTube's panels draw at their real size (Android 11 left them at 1x1 pixel) and forwards typing to them. |
| `frame.media_surface_retry` | The video decoder retries when its picture surface is still busy. |
| `frame.static_openxr_loader` | Handles YouTube's built-in OpenXR loader. |
| `frame.hw_video_decode` | FramePort's video codec (H.264 and HEVC on the hardware decoder, VP9 in software). |
| `device.text_input_window` | Opens SteamVR's keyboard for text fields. |
| `device.keep_keystore` | Keeps the sign-in keys when the container restarts. |
| `device.hybrid_app`, `device.headset_model` | Lets YouTube's mixed 2D/VR start work in Lepton. |

Every patch is described in [frameport/docs/PATCHES.md](frameport/docs/PATCHES.md).

FrameBridge, FramePort's OpenXR adapter in every converted app, also supplies two things YouTube needs that the
Frame's runtime doesn't offer: Meta's passthrough extension (for the Mixed Reality environment) and the Android
thread-settings extension (YouTube won't start without it).

## Safety

On the device these patches were developed on, the Frame's kernel faulted twice while YouTube switched from its flat
panel into immersive view with the hardware decoder playing VP9. This setup never makes that switch (YouTube starts
in immersive view), and VP9 never uses the hardware decoder. If your Frame restarts on its own while YouTube plays,
please open an issue with FramePort's diagnostics (game page → Troubleshoot).

## Repository layout

| Path | What it is |
|---|---|
| `frameport/` | FramePort with the YouTube VR patches. Based on [spoopyghosty0/frameport](https://github.com/spoopyghosty0/frameport) at commit `72c71fb`. |
| `extras/youtube-8k/` | The optional 8K video codec, its installer and instructions. Not used unless you install it. |

Tests: `cd frameport`, `uv sync --extra dev`, `uv run pytest`.

## What not to share

Never commit or publish the original or patched YouTube VR APK, anything extracted from it, signing keys, SSH keys,
or account data. FramePort keeps its signing keys and your library in its own data folder, outside this repository.

## License

GPL-3.0 (see [LICENSE](LICENSE)), like FramePort. The video codecs include FFmpeg (LGPL 2.1) and, in the 8K codec,
dav1d (BSD 2-Clause); their license texts are next to each codec. Not affiliated with Google, Valve or Meta.
YouTube is a trademark of Google LLC.
