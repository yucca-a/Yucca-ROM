#!/usr/bin/env python3
"""Extract Samsung S24 Ultra (e3q, WCN7850 kiwi_v2) Wi-Fi 7 userspace & config assets."""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

PARTITIONS = ("system", "system_ext", "vendor", "product")


def readelf_needed(path: Path) -> list[str]:
    res = subprocess.run(["readelf", "-d", str(path)], capture_output=True, text=True, check=False)
    return re.findall(r"\(NEEDED\)\s+Shared library:\s+\[([^\]]+)\]", res.stdout)


def mount_ro(img: Path, mnt: Path) -> bool:
    mnt.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(["mount", "-o", "ro,loop", str(img), str(mnt)], capture_output=True, text=True)
    if res.returncode == 0:
        return True
    for fstype in ("erofs", "ext4", "f2fs"):
        res = subprocess.run(["mount", "-t", fstype, "-o", "ro,loop", str(img), str(mnt)], capture_output=True, text=True)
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


def add_file(selected: dict[str, Path], rel: str, src: Path) -> None:
    if src.is_file() and not src.is_symlink():
        selected[rel.lstrip("/")] = src


def extract_bundle(core_root: Path, stock_zip: Path, model: str, device: str, out_tar: Path, delete_stock: bool) -> None:
    sys.path.insert(0, str(core_root / "builder"))
    sys.path.insert(0, str(core_root / ".github/scripts"))
    from probe_samsung_super import extract_super_only

    with tempfile.TemporaryDirectory(prefix=f"wifi7-{device}-", dir=os.getenv("ROM_WORK_DIR", "/var/tmp")) as tmp:
        work = Path(tmp)
        images = work / "images"
        mnt_root = work / "mnt"
        info_dir = work / "info"
        apex_out = work / "apex_libs"
        images.mkdir()
        mnt_root.mkdir()
        info_dir.mkdir()
        apex_out.mkdir()

        info = extract_super_only(stock_zip, images, work, model, delete_archive=delete_stock)
        parts = info["partitions"]

        mounts: dict[str, Path] = {}
        extra_mounts: list[Path] = []
        try:
            for base in PARTITIONS:
                part_name = f"{base}_a" if f"{base}_a" in parts and parts[f"{base}_a"][2] else base
                if part_name not in parts or not parts[part_name][2]:
                    continue
                img = images / f"{parts[part_name][2]}.img"
                if img.is_file() and mount_ro(img, mnt_root / base):
                    mounts[base] = mnt_root / base

            sys_root = part_root(mounts, "system")
            vnd_root = part_root(mounts, "vendor")
            prd_root = part_root(mounts, "product")
            if not vnd_root:
                raise RuntimeError("Failed to mount vendor partition")

            selected: dict[str, Path] = {}

            # 1. Build info
            build_lines = []
            for label, bp in (("system", sys_root / "build.prop" if sys_root else None), ("vendor", vnd_root / "build.prop")):
                if bp and bp.is_file():
                    for line in bp.read_text(errors="replace").splitlines():
                        if any(line.startswith(k) for k in (
                            "ro.build.display.id=", "ro.product.system.model=",
                            "ro.product.vendor.model=", "ro.build.version.incremental=",
                            "ro.build.version.release=", "ro.vndk.version=",
                            "ro.board.api_level=", "ro.vendor.build.version.release=",
                        )):
                            build_lines.append(f"[{label}] {line}")
            (info_dir / "build.txt").write_text("\n".join(build_lines) + "\n")

            # 2. Vendor Wi-Fi configs & binaries
            for rel in (
                "etc/wifi/kiwi_v2/WCNSS_qcom_cfg.ini",
                "etc/wifi/wpa_supplicant.conf",
                "etc/wifi/wpa_supplicant_overlay.conf",
                "etc/wifi/p2p_supplicant_overlay.conf",
                "bin/hw/wpa_supplicant",
                "bin/hw/hostapd",
                "etc/vintf/manifest/android.hardware.wifi.supplicant.xml",
                "etc/vintf/manifest/android.hardware.wifi.hostapd.xml",
            ):
                add_file(selected, f"vendor/{rel}", vnd_root / rel)

            for rc_dir in (vnd_root / "etc/init",):
                if rc_dir.is_dir():
                    for rc in sorted(rc_dir.glob("*.rc")):
                        if any(k in rc.name.lower() for k in ("supplicant", "hostapd")):
                            add_file(selected, f"vendor/etc/init/{rc.name}", rc)

            # 3. Vendor Wi-Fi supplicant/hostapd/keystore/wifi HAL libs
            vnd_lib64 = vnd_root / "lib64"
            if vnd_lib64.is_dir():
                for so in sorted(vnd_lib64.glob("*.so")):
                    n = so.name.lower()
                    if any(k in n for k in ("supplicant", "hostapd", "keystore-wifi", "keystore-engine-wifi", "secnativefeature")):
                        add_file(selected, f"vendor/lib64/{so.name}", so)

            # 4. Product Wi-Fi RRO overlays
            if prd_root and (prd_root / "overlay").is_dir():
                for apk in sorted((prd_root / "overlay").glob("*Wifi*.apk")):
                    add_file(selected, f"product/overlay/{apk.name}", apk)
                for apk in sorted((prd_root / "overlay").glob("*wifi*.apk")):
                    add_file(selected, f"product/overlay/{apk.name}", apk)

            # 5. Inspect DT_NEEDED of wpa_supplicant & hostapd and pull any supplicant/hostapd NDK stubs from VNDK APEX
            dt_lines = []
            needed_all: set[str] = set()
            for bin_rel in ("vendor/bin/hw/wpa_supplicant", "vendor/bin/hw/hostapd"):
                if bin_rel in selected:
                    deps = readelf_needed(selected[bin_rel])
                    needed_all.update(deps)
                    dt_lines.append(f"=== {bin_rel} ===")
                    for d in deps:
                        dt_lines.append(f"  NEEDED: {d}")
                    # Also check 11be / MLO / SET_WIFI7 strings
                    raw = selected[bin_rel].read_bytes().decode("latin1")
                    hits = sorted({m for m in re.findall(r"[A-Za-z0-9_./:-]{4,80}", raw)
                                   if re.search(r"CONFIG_IEEE80211|SET_WIFI7|NUM_ALLOWED_MLO|mld_addr|mlo_link|disable_eht|v2\.1", m)})
                    dt_lines.append(f"  KEY_STRINGS({len(hits)}): " + ", ".join(hits[:40]))

            # Search VNDK APEXes for any needed wifi.supplicant / wifi.hostapd NDK libs not already in vendor/lib64
            missing_aidl = {d for d in needed_all if ("supplicant" in d or "hostapd" in d) and f"vendor/lib64/{d}" not in selected}
            if missing_aidl and sys_root:
                for apex_dir in (sys_root / "apex", part_root(mounts, "system_ext") / "apex" if part_root(mounts, "system_ext") else None):
                    if not apex_dir or not apex_dir.is_dir():
                        continue
                    for apex in sorted(apex_dir.glob("*vndk*.apex")):
                        try:
                            with zipfile.ZipFile(apex) as zf:
                                if "apex_payload.img" in zf.namelist():
                                    payload = work / f"{apex.stem}_payload.img"
                                    payload.write_bytes(zf.read("apex_payload.img"))
                                    amnt = mnt_root / apex.stem
                                    if mount_ro(payload, amnt):
                                        extra_mounts.append(amnt)
                                        for lib in sorted(missing_aidl):
                                            cand = amnt / "lib64" / lib
                                            if cand.is_file():
                                                dst = apex_out / lib
                                                dst.write_bytes(cand.read_bytes())
                                                selected[f"vendor/lib64/{lib}"] = dst
                                                dt_lines.append(f"  EXTRACTED_FROM_APEX({apex.name}): {lib}")
                        except Exception as exc:
                            dt_lines.append(f"  APEX_WARN({apex.name}): {exc}")

            (info_dir / "dt_needed.txt").write_text("\n".join(dt_lines) + "\n")

            # Also record vendor/firmware/kiwi directory listing (metadata only)
            fw_dir = vnd_root / "firmware/kiwi"
            if fw_dir.is_dir():
                fw_list = [f"{p.name} ({p.stat().st_size} bytes)" for p in sorted(fw_dir.iterdir())]
                (info_dir / "firmware_kiwi_list.txt").write_text("\n".join(fw_list) + "\n")

            out_tar.parent.mkdir(parents=True, exist_ok=True)
            with tarfile.open(out_tar, "w:gz") as tf:
                for f in sorted(info_dir.iterdir()):
                    tf.add(f, arcname=f"info/{f.name}")
                for rel, src in sorted(selected.items()):
                    tf.add(src, arcname=f"files/{rel}")
            print(f"[OK] Wrote {out_tar} ({out_tar.stat().st_size} bytes, {len(selected)} files)", flush=True)
        finally:
            for m in reversed(extra_mounts + list(mounts.values())):
                subprocess.run(["umount", str(m)], check=False)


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
