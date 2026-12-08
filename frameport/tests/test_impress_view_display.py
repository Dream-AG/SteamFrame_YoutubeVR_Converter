"""frame.impress_view_display_size: the smali transform (synthetic class, no Google code)."""
from frameport.patches.frame import impress_view_display as ivd

CLS, VD, P = ivd.CLASS, ivd.VD, ivd.PRESENTATION


def _smali(drop: str = "") -> str:
    s = f""".class public final {CLS}
.super Ljava/lang/Object;

.field private virtualDisplay:{VD}
.field private presentation:{P}
.field private final view:Landroid/view/View;
.field private nativeAndroidViewRenderer:J
.field private virtualDisplayHeight:I
.field private final context:Landroid/content/Context;

.method private initializeOnMainThread()V
    .registers 10
    invoke-static {{v2, v3, v4, v5}}, {CLS}->nSetRenderViewSurfaceDimensions(JII)V
    invoke-virtual/range {{v2 .. v8}}, {ivd.CREATE}

    .line 131
    move-result-object v0

    iput-object v0, p0, {CLS}->virtualDisplay:{VD}
    return-void
.end method

.method private synthetic lambda$release$0()V
    .registers 2
    iget-object v0, p0, {CLS}->presentation:{P}
    invoke-virtual {{v0}}, {P}->cancel()V
    return-void
.end method

.method private synthetic lambda$setSurface$0(Landroid/view/Surface;)V
    .registers 6
    iget-object v0, p0, {CLS}->virtualDisplay:{VD}
    invoke-virtual {{v0, p1}}, {VD}->setSurface(Landroid/view/Surface;)V
    return-void
.end method

.method private synthetic lambda$dispatchTouchEventToView$0(Landroid/view/MotionEvent;)V
    .registers 6
    iget-object v0, p0, {CLS}->view:Landroid/view/View;
    invoke-virtual {{v0, p1}}, Landroid/view/View;->dispatchTouchEvent(Landroid/view/MotionEvent;)Z
    return-void
.end method

.method private synthetic lambda$dispatchGenericMotionEventToView$0(Landroid/view/MotionEvent;)V
    .registers 6
    iget-object v0, p0, {CLS}->view:Landroid/view/View;
    invoke-virtual {{v0, p1}}, Landroid/view/View;->dispatchGenericMotionEvent(Landroid/view/MotionEvent;)Z
    return-void
.end method

.method public onLayoutChange(Landroid/view/View;IIIIIIII)V
    .registers 10
    iget-object p2, p0, {CLS}->virtualDisplay:{VD}
    invoke-virtual {{p2, p4, p3, p1}}, {VD}->resize(III)V
    iget-wide p1, p0, {CLS}->nativeAndroidViewRenderer:J
    iget p3, p0, {CLS}->virtualDisplayHeight:I
    iget p4, p0, {CLS}->virtualDisplayHeight:I
    invoke-static {{p1, p2, p3, p4}}, {CLS}->nSetRenderViewSurfaceDimensions(JII)V
    return-void
.end method

.method private startPresentation()V
    .registers 4
    new-instance v1, {P}
    invoke-direct {{v1, v0, v2}}, {P}-><init>(Landroid/content/Context;Landroid/view/Display;)V
    return-void
.end method
"""
    return s.replace(drop, "") if drop else s


def test_all_edits():
    out = ivd.patch_smali(_smali())
    assert out is not None
    assert out.count(f"invoke-static {{v0, v1, v2}}, {ivd.SCHEDULE}") == 2
    assert out.count("move-object/from16 v2, p0") == 2
    assert "public fpRenative(I)V" in out and "public fpContext()Landroid/content/Context;" in out and out.count("fpRenativeState:I") >= 4
    assert out.count(f"iget-object v1, p0, {CLS}->view:Landroid/view/View;") == 2
    assert out.index(ivd.SCHEDULE) > out.index("->virtualDisplay:" + VD)
    assert f"new-instance v1, {ivd.KEEP}" in out
    assert f"invoke-direct {{v1, v0, v2}}, {ivd.KEEP}-><init>" in out
    assert f"{P}->dismiss()V" in out and "->cancel()V" not in out
    assert f"invoke-static {{v0, p1}}, {ivd.DISPATCH}" in out and "->dispatchTouchEvent(" not in out
    assert f"invoke-static {{v0, p1}}, {ivd.GENERIC}" in out and "->dispatchGenericMotionEvent(" not in out
    assert f"invoke-static {{p0, v4, v5}}, {ivd.DIMS}" in out and f"invoke-static {{p0, p3, p4}}, {ivd.DIMS}" in out


def test_idempotent_and_fail_safe():
    assert ivd.patch_smali(ivd.patch_smali(_smali())) is None
    assert ivd.patch_smali(_smali(f"    invoke-virtual {{v0}}, {P}->cancel()V\n")) is None
    assert ivd.patch_smali(_smali("private startPresentation()V")) is None
    assert ivd.patch_smali(_smali().replace("initializeOnMainThread", "other")) is None


def test_locals_and_free_register():
    body = "\n".join([".method private synthetic lambda$x(Landroid/view/Surface;J)V", "    .registers 8",
                      "    move v0, v1", "    return-void", ".end method"])
    assert ivd._locals(body) == 4
    assert ivd._free_reg(body, body.index("move"), set()) == 2


def test_helpers_reference_their_classes():
    assert f".class public final {ivd.HELPER}" in ivd.SIZE_FIX_SMALI
    assert f".super {P}" in ivd.KEEP_SMALI and "cancel()V" in ivd.KEEP_SMALI
    assert "->dispatchTouchEvent(" in ivd.DIAG_SMALI and "setLocation(FF)V" in ivd.DIAG_SMALI
    # a release outside the panel (the ray left it when SteamVR's keyboard opened) is a cancel
    assert "->setAction(I)V" in ivd.DIAG_SMALI and ":outside" in ivd.DIAG_SMALI


def test_typing_bridge():
    assert f"invoke-static {{p1, p2}}, {ivd.KEYS}->watch(" in ivd.SIZE_FIX_SMALI
    assert f"{ivd.KEYS}->key(Landroid/view/KeyEvent;)Z" in ivd.KEEP_SMALI
    assert "dispatchKeyEvent(Landroid/view/KeyEvent;)Z" in ivd.KEEP_SMALI
    k = ivd.KEYS_SMALI
    assert "Ljava/lang/reflect/Proxy;->newProxyInstance(" in k and "Landroid/view/Window$Callback;" in k
    assert "onEditorAction(I)V" in k and "onCheckIsTextEditor()Z" in k
    assert all(f"{c:#x} -> :typing" in k for c in ivd.KEY_CODES)
    assert "->original:Ljava/lang/Object;" in ivd.KEYS_HANDLER_SMALI
    assert {"Keys.smali", "KeysHandler.smali"} <= set(ivd.HELPERS)
    # a click in a text field puts the cursor there, again after SteamVR's keyboard opens
    assert "Caret.smali" in ivd.HELPERS and "getOffsetForPosition(FF)I" in ivd.CARET_SMALI
    assert "postDelayed(Ljava/lang/Runnable;J)Z" in ivd.CARET_SMALI and "->place(" in ivd.KEYS_SMALI
    assert ivd.patch_smali(_smali(".field private final context:Landroid/content/Context;\n")) is None


def test_size_fix_changes_the_height_and_back():
    s = ivd.SIZE_FIX_SMALI
    assert "add-int/lit8 v8, v4, 0x1" in s and f"{ivd.HELPER}->h0:I" in s
    assert s.count(f"{ivd.VD}->resize(III)V") == 2
    assert "fromThread()Z" in ivd.KEYS_SMALI and "mActivities" in ivd.KEYS_SMALI


def test_keyboard_request_on_text_field_focus():
    k = ivd.KEYS_SMALI
    assert ".implements Landroid/view/ViewTreeObserver$OnGlobalFocusChangeListener;" in k
    assert "addOnGlobalFocusChangeListener(" in k and '"fp_keyboard"' in k
    assert "Ljava/lang/reflect/Proxy;->getInvocationHandler(" in k
    # tapping the field that already has focus (keyboard closed with its check key) asks again
    assert f"invoke-static {{p0, v1, v2}}, {ivd.KEYS}->tapped(Landroid/view/View;FF)V" in ivd.DIAG_SMALI
    assert ".method public static tapped(Landroid/view/View;FF)V" in k and "findFocus()" in k


def test_size_fix_after_the_apps_own_resize():
    # YouTube's small/medium/large screen resizes the panel display in onLayoutChange (no free locals there)
    out = ivd.patch_smali(_smali())
    resize = out.index(f"{VD}->resize(III)V")
    assert out.index(f"iget-object p4, p0, {CLS}->view:Landroid/view/View;") > resize
    assert out.index(f"invoke-static {{p2, p4, p0}}, {ivd.SCHEDULE}") > resize
    # a size register the method still reads after the call can't hold the view: the next free one does
    p4_read = _smali().replace(f"    iget p4, p0, {CLS}->virtualDisplayHeight:I\n", "")
    assert f"invoke-static {{p2, p3, p0}}, {ivd.SCHEDULE}" in ivd.patch_smali(p4_read)
    # none free (all three still read after the call): nothing changes
    all_read = p4_read.replace("    iget p3, p0, ", "    iget p0, p0, ").replace("    iget-wide p1, p0, ", "    iget-wide p0, p0, ")
    assert ivd.patch_smali(all_read) is None
    # only the newest pair of a display acts, sized from the view the app sizes the display to
    s = ivd.SIZE_FIX_SMALI
    assert f"{ivd.HELPER}->latest:Ljava/util/WeakHashMap;" in s and "if-ne v1, p0, :end" in s
    assert "invoke-virtual {v10}, Landroid/view/View;->getWidth()I" in s
