"""Let YouTube VR's hybrid panel enter its immersive activity on Lepton.

YouTube checks both the `oculus.software.vr.app.hybrid` system feature (provided by device.hybrid_app) and whether
Android's Build identity says Meta/Oculus on ARM. Lepton reports Valve, even when FramePort's OpenXR identity is
Quest 3, so the app rejects its own VR button. Patch only the app-local boolean device-family test. The current
obfuscated class is guarded by stable Android fields and string constants, so a changed app fails safe.
"""
from __future__ import annotations

from ...analysis import elf
from ...apk.dex import Dex
from ..base import ApkContext, Patch, Suggestion, register
from . import artifact

PACKAGE = "com.google.android.apps.youtube.vr.oculus"
FEATURE = "oculus.software.vr.app.hybrid"
BUILD = "Landroid/os/Build;"
DEVICE_CLASS = "Lgnc;"
SELECTOR_CLASS = "Lgnl;"
ACTIVITY = "Landroid/app/Activity;"
REQUIRED_FIELDS = {(BUILD, "Ljava/lang/String;", "MANUFACTURER"),
                   (BUILD, "Ljava/lang/String;", "CPU_ABI")}
REQUIRED_STRINGS = {"Oculus", "Meta", "x86"}
SELECTOR_CALLS = {(SELECTOR_CLASS, "g", f"({ACTIVITY})Z"),
                  (SELECTOR_CLASS, "l", f"({ACTIVITY})Z"),
                  ("Logc;", "h", "(JZ)Z")}
EXPECTED = {f"{DEVICE_CLASS}.f", f"{SELECTOR_CLASS}.m"}
# "Go to panel mode" in immersive view: starts the 2D panel activity (or asks Meta's shell to, through a HOME intent
# carrying it as a PendingIntent) and finishes the immersive task. Lepton has no such shell (Android's launcher came
# up, YouTube gone, 2026-12-07), and the panel -> immersive handoff is where the Frame's kernel faulted twice, so the
# switch does nothing: immersive view stays. Matched by its own strings, never by name alone.
PANEL_SWITCH_STRINGS = {"extra_launch_in_home_pending_intent",
                        "com.google.android.apps.youtube.vr.activities.InternalYouTubeVrPanel2Activity"}
IMPRESS_LIB = "libyoutube_vr_impress_jni.so"
GL_SHIM = "libglshim.so"


def _references(dex: Dex, code: int) -> tuple[set[tuple[str, str, str]], set[str]]:
    fields: set[tuple[str, str, str]] = set()
    strings: set[str] = set()
    for _pos, units in dex._insns(code):
        op = units[0] & 0xFF
        if op == 0x1A:  # const-string vAA, string@BBBB
            strings.add(dex.string(units[1]))
        elif op == 0x1B:  # const-string/jumbo vAA, string@BBBBBBBB
            strings.add(dex.string(units[1] | units[2] << 16))
        elif 0x52 <= op <= 0x6D:  # iget..sput-short: field@BBBB is the second code unit
            fields.add(dex.field(units[1]))
    return fields, strings


def patch_dex(dex: Dex) -> list[str]:
    """Patch YouTube's Quest identity gate and its legacy-vs-Impress immersive renderer selector."""
    done = []
    for idx, code in dex.class_methods(DEVICE_CLASS):
        if dex.descriptor(idx) != "()Z" or dex.code_header(code)[1] != 0:
            continue
        fields, strings = _references(dex, code)
        if REQUIRED_FIELDS <= fields and REQUIRED_STRINGS <= strings:
            if dex.return_early(code, "Z", boolean_value=True):
                done.append(f"{DEVICE_CLASS}.{dex.method(idx)[1]}")
    for idx, code in dex.class_methods(SELECTOR_CLASS):
        if dex.method(idx)[1] != "m" or dex.descriptor(idx) != f"({ACTIVITY})Z":
            continue
        calls = {(dex.method(i)[0], dex.method(i)[1], dex.descriptor(i)) for i in dex.invoked(code)}
        if SELECTOR_CALLS <= calls and dex.return_early(code, "Z", boolean_value=True):
            done.append(f"{SELECTOR_CLASS}.{dex.method(idx)[1]}")
    return done + stay_immersive(dex)


def stay_immersive(dex: Dex) -> list[str]:
    """Turn YouTube's immersive -> panel switch into a no-op (see PANEL_SWITCH_STRINGS)."""
    done = []
    for idx, code in dex.class_methods(SELECTOR_CLASS):
        if dex.descriptor(idx) != f"({ACTIVITY})V":
            continue
        if PANEL_SWITCH_STRINGS <= _references(dex, code)[1] and dex.return_void(code):
            done.append(f"{SELECTOR_CLASS}.{dex.method(idx)[1]}")
    return done


class YouTubeHybridMode(Patch):
    id = "frame.youtube_hybrid_mode"
    title = "YouTube VR: allow panel to enter immersive mode"
    description = ("YouTube's panel checks for a Meta/Oculus Android build before it starts its immersive activity. "
                   "Lepton reports Valve even when the OpenXR headset identity is Quest 3, and YouTube's unavailable "
                   "server flag otherwise selects its obsolete renderer. The app-local checks report supported and "
                   "select Impress, while Android's global identity remains unchanged. Its Impress video shaders also "
                   "use a Qualcomm-only bias argument with external-OES textures; the GL shim removes only that invalid "
                   "argument so Mesa can compile the immersive video materials. 'Go to panel mode' stays in immersive "
                   "view: it would hand over to Meta's home shell, which Lepton doesn't have, and leave only Android's "
                   "launcher.")
    order = 49
    revision = 4
    needs_vr = False
    requires = ("device.hybrid_app",)

    def applies(self, a):
        return a.package == PACKAGE and FEATURE in ((a.extra or {}).get("features") or {})

    def detect(self, a):
        if self.applies(a):
            return Suggestion(True, "YouTube's panel otherwise rejects its immersive activity on Lepton's Valve "
                                    "Android identity.")
        return None

    def apply(self, ctx: ApkContext) -> bool:
        changed = False
        patched: set[str] = set()
        for name in sorted(n for n in ctx.ws.names() if n.startswith("classes") and n.endswith(".dex")):
            data = ctx.ws.read(name)
            if FEATURE.encode() not in data or any(s.encode() not in data for s in REQUIRED_STRINGS):
                continue
            dex = Dex(data)
            methods = patch_dex(dex)
            if methods:
                ctx.ws.put(name, dex.finish())
                ctx.notes.append(f"{name}: YouTube hybrid device gate patched ({', '.join(methods)})")
                patched.update(methods)
                changed = True
        complete = EXPECTED <= patched
        detail = "Meta/Oculus device check and Impress selector" if complete else (
            "missing " + ", ".join(sorted(EXPECTED - patched)))
        ctx.checks.append(("YouTube hybrid immersive gate", complete, detail))
        switch = sorted(m for m in patched if m not in EXPECTED)
        ctx.checks.append(("YouTube stays in immersive view", len(switch) == 1,
                           switch[0] if len(switch) == 1 else f"{len(switch)} panel switch methods found"))
        shader_ok = False
        if ctx.ws.abi == "arm64-v8a" and ctx.ws.has(ctx.ws.lib(IMPRESS_LIB)):
            data = ctx.ws.read_lib(IMPRESS_LIB)
            if GL_SHIM not in elf.needed(data):
                ctx.ws.put(ctx.ws.lib(IMPRESS_LIB), elf.add_needed(data, GL_SHIM))
                ctx.notes.append(f"{IMPRESS_LIB}: GL shim loaded for external-OES video shaders")
                changed = True
            shim = artifact(ctx.ws.abi, GL_SHIM)
            if not ctx.ws.has(ctx.ws.lib(GL_SHIM)) or ctx.ws.read_lib(GL_SHIM) != shim:
                ctx.ws.put(ctx.ws.lib(GL_SHIM), shim)
                changed = True
            shader_ok = GL_SHIM in elf.needed(ctx.ws.read_lib(IMPRESS_LIB))
        ctx.checks.append(("YouTube immersive video shaders", shader_ok,
                           "external-OES texture bias handled by GL shim" if shader_ok else IMPRESS_LIB + " missing"))
        return changed


register(YouTubeHybridMode)
