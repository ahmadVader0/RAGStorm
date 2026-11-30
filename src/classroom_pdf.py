"""Render Word documents with a temporary, private LibreOffice Writer profile."""

import ctypes
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def _writer_library(source, target, program, profile):
    """Use the stable LibreOfficeKit C API for in-process conversion on Linux."""
    ptr = ctypes.c_void_p
    char = ctypes.c_char_p
    library = ctypes.CDLL(str(program / "libmergedlo.so"), mode=ctypes.RTLD_GLOBAL)
    init = library.libreofficekit_hook_2
    init.argtypes = [char, char]
    init.restype = ptr
    office = init(os.fsencode(program), profile.as_uri().encode())
    if not office:
        raise RuntimeError("LibreOfficeKit could not initialize Writer.")

    def method(obj, index, result, *args):
        # Stable vtable entries: size, destroy, documentLoad/saveAs.
        table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ptr)))[0]
        return ctypes.CFUNCTYPE(result, ptr, *args)(table[index])

    document = None
    try:
        document = method(office, 2, ptr, char)(office, source.as_uri().encode())
        if not document or not method(document, 2, ctypes.c_int, char, char, char)(
            document, target.as_uri().encode(), b"pdf", None
        ):
            raise RuntimeError(f"Writer failed to export {source.name}")
    finally:
        if document:
            method(document, 1, None)(document)
        method(office, 1, None)(office)


def render_pdf(source):
    source = source.resolve()
    target = source.with_suffix(".pdf")
    with TemporaryDirectory(dir=source.parent) as tmp:
        stage = Path(tmp)
        profile = stage / "profile"
        profile.mkdir()
        exe = shutil.which("libreoffice") or shutil.which("soffice")
        staged_pdf = stage / target.name
        if exe:
            command = [
                exe,
                "-env:UserInstallation=" + profile.as_uri(),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(stage),
                str(source),
            ]
            try:
                subprocess.run(command, capture_output=True, timeout=30, check=False)
            except subprocess.TimeoutExpired:
                pass
        if not staged_pdf.is_file():
            program = Path("/usr/lib/libreoffice/program")
            if not (program / "libmergedlo.so").is_file():
                raise RuntimeError(
                    "Install LibreOffice Writer to export the paper and student guide."
                )
            fallback = stage / "kit-profile"
            fallback.mkdir()
            env = os.environ.copy()
            env["SAL_USE_VCLPLUGIN"] = "svp"
            env["LD_LIBRARY_PATH"] = str(program) + os.pathsep + env.get("LD_LIBRARY_PATH", "")
            subprocess.run(
                [sys.executable, __file__, str(source), str(staged_pdf), str(program), str(fallback)],
                check=True,
                timeout=60,
                env=env,
            )
        if not staged_pdf.is_file() or staged_pdf.stat().st_size < 100:
            raise RuntimeError(f"Writer did not produce a readable PDF for {source.name}")
        staged_pdf.replace(target)


if __name__ == "__main__":
    _writer_library(*(Path(arg) for arg in sys.argv[1:]))
    # The isolated export worker has closed Writer and flushed the output.
    # Skip native global destructors, which can crash after Writer shutdown.
    os._exit(0)
