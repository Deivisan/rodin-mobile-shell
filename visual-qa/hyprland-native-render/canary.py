#!/usr/bin/env python3
"""Native offscreen gate for Aquamarine/Hyprland. No compositor, network or display."""
import ctypes as C
import fcntl
import json
import mmap
import os
import platform
import struct
import sys
from pathlib import Path

N = 32
E_NONE, RGBA, UBYTE = 0x3038, 0x1908, 0x1401
I, U, P, S = C.c_int32, C.c_uint32, C.c_void_p, C.c_char_p
result = {"size": [N, N], "wl_surface": False, "hyprland_session": False}
tl = bytes.fromhex("11 53 95 ff")
br = bytes.fromhex("b3 41 0d ff")


def func(lib, name, restype, args):
    x = getattr(lib, name)
    x.restype, x.argtypes = restype, args
    return x


def bgra_topdown(src, n):
    """Convert a tightly packed GL RGBA, bottom-up array to DRM AR24, top-down."""
    if len(src) != n*n*4:
        raise ValueError("size")
    out = bytearray(len(src))
    for y in range(n):
        for x in range(n):
            i, j = ((n-1-y)*n+x)*4, (y*n+x)*4
            r, g, b, a = src[i:i+4]
            out[j:j+4] = bytes((b, g, r, a))
    return out


def run():
    if (platform.machine() != "aarch64" or os.geteuid() == 0 or
            os.environ.get("LIBGL_ALWAYS_SOFTWARE") != "1" or
            os.environ.get("GALLIUM_DRIVER") != "llvmpipe" or
            os.environ.get("LP_NUM_THREADS") != "1" or
            Path("/dev/dri").exists() or tuple(Path("/dev").glob("mali*")) or
            os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY")):
        raise RuntimeError("requires nonroot aarch64, private /dev, llvmpipe, no displays")
    from ctypes import byref
    egl, gl = C.CDLL("libEGL.so.1"), C.CDLL("libGLESv2.so.2")
    proc = func(egl, "eglGetProcAddress", P, [S])

    def ext(name, rt, *args):
        p = proc(name.encode())
        if not p:
            raise RuntimeError(name + " unavailable")
        return C.CFUNCTYPE(rt, *args)(p)

    def checked(x, label):
        if not x:
            raise RuntimeError(f"{label}, EGL {egl.eglGetError():#x}")
        return x

    dpy = checked(ext("eglGetPlatformDisplayEXT", P, U, P, P)(0x31DD, None, None), "surfaceless")
    checked(func(egl, "eglInitialize", U, [P,P,P])(dpy, None, None), "eglInitialize")
    extn = func(egl, "eglQueryString", S, [P,I])(dpy, 0x3055).decode().split()
    result["egl_extensions"] = {k:k in extn for k in (
        "EGL_KHR_no_config_context", "EGL_KHR_surfaceless_context", "EGL_EXT_image_dma_buf_import",
        "EGL_EXT_image_dma_buf_import_modifiers")}
    checked(func(egl, "eglBindAPI", U, [U])(0x30A0), "eglBindAPI")
    ctx = checked(func(egl, "eglCreateContext", P, [P,P,P,P])(dpy,None,None,(I*3)(0x3098,3,E_NONE)), "configless ES3")
    checked(func(egl, "eglMakeCurrent", U, [P,P,P,P])(dpy,None,None,ctx), "make current")
    get = func(gl, "glGetString", S, [U])
    result.update(renderer=get(0x1F01).decode(), version=get(0x1F02).decode())
    if "llvmpipe" not in result["renderer"].lower():
        raise RuntimeError("not the specified software renderer")
    gext = get(0x1F03).decode().split()
    result["GL_EXT_texture_format_BGRA8888"] = "GL_EXT_texture_format_BGRA8888" in gext
    content = (C.c_ubyte*(N*N*4))()
    rb, fb = U(), U()
    gl.glGenRenderbuffers(1, byref(rb)); gl.glBindRenderbuffer(0x8D41, rb)
    gl.glRenderbufferStorage(0x8D41, 0x8058, N, N)
    gl.glGenFramebuffers(1, byref(fb)); gl.glBindFramebuffer(0x8D40,fb)
    gl.glFramebufferRenderbuffer(0x8D40,0x8CE0,0x8D41,rb)
    if gl.glCheckFramebufferStatus(0x8D40) != 0x8CD5:
        raise RuntimeError("incomplete conventional framebuffer")
    clear = func(gl,"glClearColor",None,[C.c_float]*4)

    def draw():
        gl.glDisable(0x0C11); clear(*(v/255. for v in br)); gl.glClear(0x4000)
        gl.glEnable(0x0C11); gl.glScissor(0,N//2,N//2,N//2)
        clear(*(v/255. for v in tl)); gl.glClear(0x4000); gl.glDisable(0x0C11)

    draw()
    func(gl,"glReadPixels",None,[I,I,I,I,U,U,P])(0,0,N,N,RGBA,UBYTE,content)
    gl.glFinish()
    if gl.glGetError(): raise RuntimeError("GL readback failed")
    expected = b"".join((tl if y>=N//2 and x<N//2 else br)
                        for y in range(N) for x in range(N))
    if bytes(content) != expected: raise RuntimeError("bad RGBA pixels")
    result["offscreen_rgba"] = "PASS"
    # udmabuf requires a page-aligned, shrink-sealed memfd.
    size = ((len(content)+mmap.PAGESIZE-1)//mmap.PAGESIZE)*mmap.PAGESIZE
    mfd = os.memfd_create("rodin-hypr-canary", os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC)
    os.ftruncate(mfd, size); fcntl.fcntl(mfd, fcntl.F_ADD_SEALS, fcntl.F_SEAL_SHRINK)
    ud = os.open("/dev/udmabuf", os.O_RDWR|os.O_CLOEXEC)
    # _IOW('u',0x42,struct udmabuf_create); positive return is the new fd.
    create = bytearray(struct.pack("=IIQQ",mfd,1,0,size))
    db = fcntl.ioctl(ud, 0x40187542, create, True)
    out = bgra_topdown(bytes(content), N)
    # _IOW('b',0,64bit): WRITE=2, END=4; coordinate with device access.
    def sync(flags): fcntl.ioctl(db,0x40086200,struct.pack("=Q", flags))
    with mmap.mmap(db, size, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ|mmap.PROT_WRITE) as mem:
        sync(2)
        try: mem[:len(out)] = out
        finally: sync(6)
        sync(1)
        try: got = bytes(mem[:len(out)])
        finally: sync(5)
    expected_bgra = b"".join((bytes((149,83,17,255)) if y<N//2 and x<N//2
                               else bytes((13,65,179,255))) for y in range(N) for x in range(N))
    if got != expected_bgra: raise RuntimeError("top-down AR24 mismatch")
    result["argb8888_linear_cpu_copy"] = "PASS"
    # Test the extra operation needed by upstream CGLRenderbuffer, NOT just wl_buffer creation.
    if "EGL_EXT_image_dma_buf_import" not in extn:
        result["existing_gl_renderbuffer_import"] = "BLOCKED: EGL_EXT_image_dma_buf_import absent"
        return
    attrs = (I*13)(0x3057,N,0x3056,N,0x3271,int.from_bytes(b"AR24","little"),
                    0x3272,db,0x3273,0,0x3274,N*4,E_NONE)
    img = ext("eglCreateImageKHR",P,P,P,U,P,P)(dpy,None,0x3270,None,attrs)
    if not img:
        result["existing_gl_renderbuffer_import"] = f"BLOCKED: eglCreateImageKHR {egl.eglGetError():#x}"
        return
    gl.glGenRenderbuffers(1,byref(rb)); gl.glBindRenderbuffer(0x8D41,rb)
    ext("glEGLImageTargetRenderbufferStorageOES",None,U,P)(0x8D41,img)
    gl.glFramebufferRenderbuffer(0x8D40,0x8CE0,0x8D41,rb)
    status, error = gl.glCheckFramebufferStatus(0x8D40), gl.glGetError()
    if status!=0x8CD5 or error:
        result["existing_gl_renderbuffer_import"] = f"BLOCKED: FBO {status:#x}, GL {error:#x}"
        return
    # A known uniform write proves visibility through the exported dma-buf.
    clear(0.,1.,0.,1.); gl.glClear(0x4000); gl.glFinish()
    sync(1)
    try:
        with mmap.mmap(db,size,flags=mmap.MAP_SHARED,prot=mmap.PROT_READ) as mem:
            green = mem[:N*N*4] == bytes((0,255,0,255))*(N*N)
    finally: sync(5)
    result["existing_gl_renderbuffer_import"] = "PASS" if green and gl.glGetError()==0 else "BLOCKED: pixel mismatch"


if __name__ == "__main__":
    try:
        run()
        print(json.dumps(result,sort_keys=True))
    except Exception as err:
        result["error"] = str(err)
        print(json.dumps(result,sort_keys=True))
        sys.exit(1)
