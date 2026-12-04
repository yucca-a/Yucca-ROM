#!/usr/bin/env python3
"""Extract Samsung Audio Eraser / MultiSource Separator components from stock S24/S25 firmware."""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

PARTITIONS = ("system", "system_ext", "vendor", "product")

LIB_NAME_RE = re.compile(
    r"(eraser|multisource|source_?sep|audio_?sep|sound_?sep|mss|veframework|vekit|audio_?ai|audiosolution)",
    re.IGNORECASE,
)
ETC_NAME_RE = re.compile(
    r"(eraser|multisource|source_?sep|audio_?sep|sound_?sep|mss|audio_?ai|vekit|videoeditor|soundalive)",
    re.IGNORECASE,
)
APK_DIR_RE = re.compile(
    r"(SoundAlive|AudioEraser|MultiSource|Separator|VideoEditorLite|AudioAI)",
    re.IGNORECASE,
)
MODEL_EXTS = {".tflite", ".nnc", ".onnx", ".dlc", ".model", ".bin", ".enc", ".params", ".json"}
COMMON_AOSP_LIBS = {
    "libc.so", "libm.so", "libdl.so", "liblog.so", "libc++.so", "libz.so",
    "libutils.so", "libcutils.so", "libbase.so", "libbinder.so", "libbinder_ndk.so",
    "libhidlbase.so", "libhidlmemory.so", "libandroid.so", "libandroid_runtime.so",
    "libnativehelper.so", "libnativewindow.so", "libgui.so", "libui.so", "libsync.so",
    "libEGL.so", "libGLESv2.so", "libGLESv3.so", "libjnigraphics.so", "libhwui.so",
    "libmedia.so", "libmediandk.so", "libmedia_omx.so", "libmedia_codeclist.so",
    "libstagefright.so", "libstagefright_foundation.so", "libaudioclient.so",
    "libaudioclient_aidl_conversion.so", "libaudioprocessing.so", "libdatasource.so",
    "libsfplugin_ccodec.so", "libcodec2_vndk.so", "libion.so", "libjsoncpp.so",
    "libfloatingfeature.so", "libsonic.so", "android.hardware.common-V2-ndk.so",
}


def readelf_needed(path: Path) -> list[str]:
    res = subprocess.run(
        ["readelf", "-d", str(path)],
        capture_output=True, text=True, check=False,
    )
    return re.findall(r"\(NEEDED\)\s+Shared library:\s+\[([^\]]+)\]", res.stdout)


def extract_strings(path: Path, pattern: re.Pattern[str], limit: int = 400) -> list[str]:
    data = path.read_bytes().decode("latin1")
    hits = sorted({
        m for m in re.findall(r"[A-Za-z0-9_./:-]{4,160}", data)
        if pattern.search(m)
    })
    return hits[:limit]


def mount_ro(img: Path, mnt: Path) -> bool:
    mnt.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(["mount", "-o", "ro,loop", str(img), str(mnt)], capture_output=True, text=True)
    if res.returncode == 0:
        return True
    for fstype in ("erofs", "ext4", "f2fs"):
        res = subprocess.run(
            ["mount", "-t", fstype, "-o", "ro,loop", str(img), str(mnt)],
            capture_output=True, text=True,
        )
        if res.returncode == 0:
            return True
    print(f"[WARN] Could not mount {img.name}: {res.stderr.strip()}", flush=True)
    return False


def part_root(mounts: dict[str, Path], part: str) -> Path | None:
    p = mounts.get(part)
    if not p:
        return None
    if part == "system" and (p / "system").is_dir():
        return p / "system"
    return p


def add_path(selected: dict[str, Path], rel: str, src: Path) -> None:
    rel = rel.lstrip("/")
    if not src.exists() or src.is_symlink():
        return
    if src.is_file():
        selected[rel] = src
    elif src.is_dir():
        for child in src.rglob("*"):
            if child.is_file() and not child.is_symlink():
                sub = child.relative_to(src).as_posix()
                selected[f"{rel}/{sub}"] = child


def extract_bundle(core_root: Path, stock_zip: Path, model: str, device: str, out_tar: Path, delete_stock: bool) -> None:
    sys.path.insert(0, str(core_root / "builder"))
    sys.path.insert(0, str(core_root / ".github/scripts"))
    from probe_samsung_super import extract_super_only

    with tempfile.TemporaryDirectory(prefix=f"ae-{device}-", dir=os.getenv("ROM_WORK_DIR", "/var/tmp")) as tmp:
        work = Path(tmp)
        images = work / "images"
        mnt_root = work / "mnt"
        info_dir = work / "info"
        images.mkdir()
        mnt_root.mkdir()
        info_dir.mkdir()

        info = extract_super_only(stock_zip, images, work, model, delete_archive=delete_stock)
        parts = info["partitions"]

        mounts: dict[str, Path] = {}
        try:
            for base in PARTITIONS:
                part_name = f"{base}_a" if f"{base}_a" in parts and parts[f"{base}_a"][2] else base
                if part_name not in parts or not parts[part_name][2]:
                    continue
                img = images / f"{parts[part_name][2]}.img"
                if img.is_file() and mount_ro(img, mnt_root / base):
                    mounts[base] = mnt_root / base

            sys_root = part_root(mounts, "system")
            if not sys_root:
                raise RuntimeError("Failed to mount system partition")

            selected: dict[str, Path] = {}

            build_lines = []
            bp = sys_root / "build.prop"
            if bp.is_file():
                for line in bp.read_text(errors="replace").splitlines():
                    if any(line.startswith(k) for k in (
                        "ro.build.display.id=", "ro.product.system.model=",
                        "ro.build.version.incremental=", "ro.build.version.release=",
                    )):
                        build_lines.append(line)
            (info_dir / "build.txt").write_text("\n".join(build_lines) + "\n")

            ff_path = sys_root / "etc/floating_feature.xml"
            ff_hits: list[str] = []
            if ff_path.is_file():
                add_path(selected, "system/etc/floating_feature.xml", ff_path)
                for line in ff_path.read_text(errors="replace").splitlines():
                    if re.search(r"MULTISOURCE|AUDIO_ERASER|SOUNDALIVE|AI_VERSION|LOG_VIDEO|MEDIA_CONTEXT", line, re.I):
                        ff_hits.append(line.strip())
            (info_dir / "floating_feature_audio.txt").write_text("\n".join(ff_hits) + "\n")

            for p_name, rel in (
                ("system", "etc/audio_effects.xml"),
                ("system", "etc/audio_effects_common.conf"),
                ("vendor", "etc/audio_effects.xml"),
                ("vendor", "etc/audio_effects_sec.xml"),
            ):
                root = part_root(mounts, p_name)
                if root and (root / rel).is_file():
                    add_path(selected, f"{p_name}/{rel}", root / rel)

            for pub in (sys_root / "etc").glob("public.libraries-*.txt"):
                add_path(selected, f"system/etc/{pub.name}", pub)

            lib_index: dict[str, tuple[str, Path]] = {}
            all_candidates: list[str] = []
            for p_name in PARTITIONS:
                root = part_root(mounts, p_name)
                if not root:
                    continue
                for lib_sub in ("lib64", "lib64/soundfx"):
                    ldir = root / lib_sub
                    if not ldir.is_dir():
                        continue
                    for f in ldir.iterdir():
                        if f.is_file() and not f.is_symlink() and f.name.endswith(".so"):
                            lib_index.setdefault(f.name, (f"{p_name}/{lib_sub}/{f.name}", f))
                            if LIB_NAME_RE.search(f.name):
                                add_path(selected, f"{p_name}/{lib_sub}/{f.name}", f)
                                all_candidates.append(f"{p_name}/{lib_sub}/{f.name}")

            vefwk = sys_root / "lib64/libveframework.videoeditor.samsung.so"
            vefwk_needed: list[str] = []
            if vefwk.is_file():
                add_path(selected, "system/lib64/libveframework.videoeditor.samsung.so", vefwk)
                vefwk_needed = readelf_needed(vefwk)
                (info_dir / "veframework_needed.txt").write_text("\n".join(vefwk_needed) + "\n")

                vefwk_syms = extract_strings(
                    vefwk,
                    re.compile(r"_ZN12VEMultimedia\d+(Audio|Analyze|Eraser|Sep|Mss|MultiSource|Solution)", re.I),
                    limit=500,
                )
                (info_dir / "veframework_analyze_syms.txt").write_text("\n".join(vefwk_syms) + "\n")

                vefwk_strs = extract_strings(
                    vefwk,
                    re.compile(r"(\.so$|/system/|/vendor/|eraser|multisource|separator|source_?sep|mss|tflite|nnc|AudioSeparation)", re.I),
                    limit=500,
                )
                (info_dir / "veframework_strings.txt").write_text("\n".join(vefwk_strs) + "\n")

                for s in vefwk_strs:
                    if s.endswith(".so"):
                        base_so = Path(s).name
                        if base_so in lib_index and base_so not in COMMON_AOSP_LIBS:
                            rel_so, src_so = lib_index[base_so]
                            add_path(selected, rel_so, src_so)

            queue = [p for rel, p in selected.items() if rel.endswith(".so")]
            seen_so = {p.name for p in queue}
            while queue:
                cur = queue.pop(0)
                for dep in readelf_needed(cur):
                    if dep in COMMON_AOSP_LIBS or dep in seen_so:
                        continue
                    seen_so.add(dep)
                    if dep in lib_index:
                        rel_so, src_so = lib_index[dep]
                        add_path(selected, rel_so, src_so)
                        queue.append(src_so)

            for p_name in PARTITIONS:
                root = part_root(mounts, p_name)
                if not root:
                    continue
                etc_dir = root / "etc"
                if not etc_dir.is_dir():
                    continue
                for entry in etc_dir.iterdir():
                    if entry.is_symlink():
                        continue
                    if ETC_NAME_RE.search(entry.name):
                        add_path(selected, f"{p_name}/etc/{entry.name}", entry)
                        all_candidates.append(f"{p_name}/etc/{entry.name}")
                for model_file in etc_dir.rglob("*"):
                    if model_file.is_file() and not model_file.is_symlink() and model_file.suffix.lower() in MODEL_EXTS:
                        rel_m = f"{p_name}/etc/{model_file.relative_to(etc_dir).as_posix()}"
                        all_candidates.append(rel_m)
                        if re.search(r"audio|sound|eraser|sep|mss|multisource|voice|noise|ve", rel_m, re.I):
                            add_path(selected, rel_m, model_file)

            for p_name in PARTITIONS:
                root = part_root(mounts, p_name)
                if not root:
                    continue
                for app_dir_name in ("priv-app", "app"):
                    adir = root / app_dir_name
                    if not adir.is_dir():
                        continue
                    for entry in adir.iterdir():
                        if entry.is_dir() and APK_DIR_RE.search(entry.name):
                            add_path(selected, f"{p_name}/{app_dir_name}/{entry.name}", entry)
                            all_candidates.append(f"{p_name}/{app_dir_name}/{entry.name}")

            (info_dir / "all_candidates.txt").write_text("\n".join(sorted(set(all_candidates))) + "\n")
            (info_dir / "bundled_files.txt").write_text(
                "\n".join(f"{rel} ({src.stat().st_size} B)" for rel, src in sorted(selected.items())) + "\n"
            )

            out_tar.parent.mkdir(parents=True, exist_ok=True)
            with tarfile.open(out_tar, "w:gz") as tf:
                for info_file in sorted(info_dir.iterdir()):
                    tf.add(info_file, arcname=f"info/{info_file.name}")
                for rel, src in sorted(selected.items()):
                    tf.add(src, arcname=f"files/{rel}")

            size_mb = out_tar.stat().st_size / (1024 * 1024)
            print(f"Created {out_tar} ({size_mb:.2f} MiB, {len(selected)} files)", flush=True)

            summary_path = os.getenv("GITHUB_STEP_SUMMARY")
            if summary_path:
                summary = [
                    f"## Samsung Audio Eraser Extraction ({device} / {model})",
                    "",
                    f"- **Archive**: `{out_tar.name}` ({size_mb:.2f} MiB, {len(selected)} files)",
                    "",
                    "### Build Info",
                    "```",
                    *build_lines,
                    "```",
                    "",
                    "### Floating Features (Audio / AI / Log)",
                    "```xml",
                    *ff_hits,
                    "```",
                    "",
                    "### libveframework DT_NEEDED",
                    "```",
                    *vefwk_needed,
                    "```",
                    "",
                    f"### Bundled Files ({len(selected)})",
                    "```",
                    *[f"{rel} ({src.stat().st_size} B)" for rel, src in sorted(selected.items())],
                    "```",
                ]
                with open(summary_path, "a", encoding="utf-8") as sf:
                    sf.write("\n".join(summary) + "\n")
        finally:
            for mnt in reversed(list(mounts.values())):
                subprocess.run(["umount", "-l", str(mnt)], check=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--core-root", required=True, type=Path)
    ap.add_argument("--zip", required=True, type=Path)
    ap.add_argument("--model", required=True)
    ap.add_argument("--device", required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--delete-stock-after-extract", action="store_true")
    args = ap.parse_args()
    extract_bundle(args.core_root, args.zip, args.model, args.device, args.out, args.delete_stock_after_extract)


if __name__ == "__main__":
    main()
