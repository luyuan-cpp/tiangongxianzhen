#!/usr/bin/env python3
"""Build < 4 MiB minigame initial boot package + remote CDN asset bundle manifest.

Guarantees WeChat / Douyin / Kuaishou / QQ / Poki / YouTube Playables first-package
compliance while loading extended sprites/atlases on demand from CDN / Addressables.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLIENT_ART_DIR = ROOT / "client" / "Assets" / "Art"
STREAMING_DIR = ROOT / "client" / "Assets" / "StreamingAssets"
CDN_DIST_DIR = ROOT / "cdn-dist"

MAX_BOOT_PACKAGE_BYTES = 4 * 1024 * 1024  # 4 MiB minigame hard cap

# Minimal initial boot assets (core UI + starter gameplay sprites + 19 repaired combat sprites)
BOOT_ALLOW_PATHS = {
    "brand/logo.png",
    "brand/icon.png",
    "design-kit/window_frame.png",
    "design-kit/title_plate.png",
    "design-kit/button_primary.png",
    "design-kit/button_primary-over.png",
    "design-kit/button_primary-down.png",
    "design-kit/button_secondary.png",
    "design-kit/close_button.png",
    "design-kit/stat_field.png",
    "design-kit/tab_horizontal.png",
    "design-kit/round_badge_taiji.png",
    "design-kit/round_badge_compass.png",
    "design-kit/nine_slice_borders.json",
    "runtime/blocks/storage/core-shard.png",
    "runtime/blocks/drills/mechanical-drill.png",
    "runtime/blocks/distribution/conveyors/conveyor-0-0.png",
    "runtime/blocks/production/kiln.png",
    "runtime/blocks/walls/copper-wall.png",
    "runtime/blocks/power/power-node.png",
    "runtime/blocks/turrets/duo/duo-preview.png",
    "runtime/blocks/turrets/scatter/scatter-preview.png",
    "runtime/blocks/turrets/arc.png",
    "runtime/blocks/turrets/hail.png",
    "runtime/blocks/defense/regen-projector.png",
    "runtime/blocks/defense/regen-projector-glow.png",
    "runtime/blocks/defense/force-projector.png",
    "runtime/blocks/defense/force-projector-top.png",
    "runtime/units/dagger.png",
    "runtime/units/crawler.png",
    "runtime/units/merui.png",
    "runtime/units/weapons/merui-weapon-heat.png",
    "runtime/units/fortress.png",
    "runtime/effects/error.png",
    "runtime/effects/bullet.png",
    "runtime/effects/bullet-back.png",
    "runtime/effects/circle-bullet.png",
    "runtime/effects/circle-bullet-back.png",
    "runtime/effects/large-bomb.png",
    "runtime/effects/large-bomb-back.png",
    "runtime/effects/large-orb.png",
    "runtime/effects/large-orb-back.png",
    "runtime/effects/mine-bullet.png",
    "runtime/effects/mine-bullet-back.png",
    "runtime/effects/missile.png",
    "runtime/effects/missile-back.png",
    "runtime/effects/missile-large.png",
    "runtime/effects/missile-large-back.png",
    "runtime/effects/shell.png",
    "runtime/effects/shell-back.png",
    "runtime/blocks/environment/grass1.png",
    "runtime/blocks/environment/stone1.png",
    "runtime/blocks/environment/ore-copper1.png",
    "runtime/blocks/environment/ore-lead1.png",
    "atlas/sheets/liquid-atlas.png",
    "atlas/sheets/gas-atlas.png",
    "atlas/ATLAS-REGIONS.json",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def pack_group(rel: str) -> str:
    if rel in BOOT_ALLOW_PATHS:
        return "core-boot"
    if rel.startswith(("design-kit/", "spring-ui/", "runtime/ui/", "brand/")):
        return "remote-ui-extended"
    if rel.startswith("runtime/blocks/turrets/") or rel.startswith("runtime/blocks/defense/") or rel.startswith("runtime/effects/"):
        return "remote-combat-blocks"
    if rel.startswith("runtime/units/"):
        return "remote-units"
    if rel.startswith("runtime/blocks/"):
        return "remote-logistics-env"
    return "remote-misc"


def main() -> None:
    if not CLIENT_ART_DIR.exists():
        raise SystemExit("Run tools/sync_art_to_unity.py first.")

    STREAMING_DIR.mkdir(parents=True, exist_ok=True)
    CDN_DIST_DIR.mkdir(parents=True, exist_ok=True)

    groups: dict[str, list[Path]] = {}
    for p in sorted(CLIENT_ART_DIR.rglob("*")):
        if not p.is_file() or p.name == "art_sync_manifest.json" or p.suffix == ".meta":
            continue
        rel = p.relative_to(CLIENT_ART_DIR).as_posix()
        grp = pack_group(rel)
        groups.setdefault(grp, []).append(p)

    bundles_info = []
    boot_bytes = 0

    for grp, files in sorted(groups.items()):
        out_zip = CDN_DIST_DIR / f"{grp}.zip"
        raw_total = 0
        file_list = []
        with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for fp in files:
                rel = fp.relative_to(CLIENT_ART_DIR).as_posix()
                data = fp.read_bytes()
                raw_total += len(data)
                zf.writestr(rel, data)
                file_list.append(rel)
        zbytes = out_zip.read_bytes()
        if grp == "core-boot":
            boot_bytes = len(zbytes)
        bundles_info.append({
            "bundle_id": grp,
            "tier": "initial_boot" if grp == "core-boot" else "remote_cdn",
            "file_count": len(file_list),
            "raw_bytes": raw_total,
            "compressed_bytes": len(zbytes),
            "compressed_mib": round(len(zbytes) / (1024 * 1024), 3),
            "sha256": sha256_bytes(zbytes),
            "relative_url": f"cdn-dist/{grp}.zip",
            "sample_files": file_list[:8],
        })

    if boot_bytes >= MAX_BOOT_PACKAGE_BYTES:
        raise SystemExit(
            f"Minigame initial boot bundle exceeded 4 MiB limit: {boot_bytes} bytes!"
        )

    manifest = {
        "schema": "tiangong-cdn-manifest-v1",
        "max_boot_bytes": MAX_BOOT_PACKAGE_BYTES,
        "boot_bundle_bytes": boot_bytes,
        "boot_bundle_mib": round(boot_bytes / (1024 * 1024), 3),
        "minigame_boot_cap_passed": boot_bytes < MAX_BOOT_PACKAGE_BYTES,
        "bundles": bundles_info,
    }
    out_manifest = STREAMING_DIR / "cdn_manifest.json"
    out_manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "boot_bundle_mib": manifest["boot_bundle_mib"],
        "minigame_boot_cap_passed": manifest["minigame_boot_cap_passed"],
        "bundle_count": len(bundles_info),
        "manifest": out_manifest.relative_to(ROOT).as_posix(),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
