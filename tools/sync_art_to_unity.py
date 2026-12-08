#!/usr/bin/env python3
"""Curated lossless art sync from ./art submodule into ./client/Assets/Art.

Uses strictly repository-relative paths so any cloned machine can reproduce the exact
Unity art tree without bloating client Git history or minigame initial packages.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ART_DIR = ROOT / "art"
CLIENT_ART_DIR = ROOT / "client" / "Assets" / "Art"

# Curated runtime groups synced to Unity (covers 100% of gameplay, UI, and 19 repaired combat textures)
RUNTIME_CATEGORIES = [
    "runtime/sprites-override/blocks/storage",
    "runtime/sprites-override/blocks/drills",
    "runtime/sprites-override/blocks/distribution",
    "runtime/sprites-override/blocks/production",
    "runtime/sprites-override/blocks/power",
    "runtime/sprites-override/blocks/defense",
    "runtime/sprites-override/blocks/turrets",
    "runtime/sprites-override/blocks/walls",
    "runtime/sprites-override/blocks/extra",
    "runtime/sprites-override/effects",
    "runtime/sprites-override/items",
    "runtime/sprites-override/statuses",
    "runtime/sprites-override/teams",
    "runtime/sprites-override/shapes",
    "runtime/sprites-override/ui",
]

# Essential unit sprites (starter + bosses + merui/collaris with repaired weapon layers)
ESSENTIAL_UNIT_PREFIXES = (
    "alpha", "beta", "gamma", "dagger", "mace", "fortress", "crawler", "atrax",
    "nova", "pulsar", "flare", "horizon", "merui", "cleroi", "stell", "elude", "collaris",
)

# Essential environment tiles for the 32x24 Daoist Spirit Realm battlefield
ESSENTIAL_ENV_FILES = {
    "grass1.png", "grass2.png", "grass3.png", "stone1.png", "stone2.png",
    "sand1.png", "sand2.png", "darksand1.png", "water.png", "deepwater.png",
    "ore-copper1.png", "ore-copper2.png", "ore-lead1.png", "ore-lead2.png",
    "ore-coal1.png", "ore-titanium1.png", "ore-thorium1.png",
    "stone-wall1.png", "stone-wall2.png",
}

# Repaired 19 combat files from 5f300b7 + 2 Collaris blade layers from 123442e that MUST be present after sync
REQUIRED_REPAIRED_RELPATHS = [
    "runtime/effects/error.png",
    "runtime/blocks/defense/regen-projector-glow.png",
    "runtime/units/weapons/merui-weapon-heat.png",
    "runtime/units/weapons/collaris-weapon-blade.png",
    "runtime/units/weapons/collaris-weapon-blade-heat.png",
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
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_if_changed(src: Path, dst: Path) -> tuple[bool, int]:
    dst.parent.mkdir(parents=True, exist_ok=True)
    sz = src.stat().st_size
    if dst.exists() and dst.stat().st_size == sz and sha256_file(src) == sha256_file(dst):
        return False, sz
    shutil.copy2(src, dst)
    return True, sz


def main() -> None:
    if not ART_DIR.exists():
        raise SystemExit(f"Missing art submodule directory: {ART_DIR}")
    CLIENT_ART_DIR.mkdir(parents=True, exist_ok=True)

    synced: list[dict] = []
    copied_count = 0
    total_bytes = 0

    def record(src: Path, rel_dst: str) -> None:
        nonlocal copied_count, total_bytes
        dst = CLIENT_ART_DIR / rel_dst
        changed, sz = copy_if_changed(src, dst)
        if changed:
            copied_count += 1
        total_bytes += sz
        synced.append({
            "path": rel_dst.replace("\\", "/"),
            "source": src.relative_to(ART_DIR).as_posix(),
            "bytes": sz,
            "sha256": sha256_file(dst),
        })

    # 1. Design-kit HD UI components + 9-slice spec
    dk_dir = ART_DIR / "design-kit"
    for p in sorted(dk_dir.glob("*.png")):
        record(p, f"design-kit/{p.name}")
    for meta in ("nine_slice_borders.json", "DESIGN_KIT_SPEC.md"):
        mp = dk_dir / meta
        if mp.exists():
            record(mp, f"design-kit/{meta}")

    # 2. Brand logo & Spring Festival UI controls from source/
    logo = ART_DIR / "source" / "core" / "assets" / "sprites" / "logo.png"
    if logo.exists():
        record(logo, "brand/logo.png")
    app_icon = ART_DIR / "source" / "core" / "assets" / "icons" / "icon.png"
    if app_icon.exists():
        record(app_icon, "brand/icon.png")
    spring_ui_dir = ART_DIR / "source" / "core" / "assets-raw" / "sprites" / "ui"
    if spring_ui_dir.exists():
        for p in sorted(spring_ui_dir.glob("spring-*.png")):
            record(p, f"spring-ui/{p.name}")

    # 3. Runtime sprites-override categories
    for cat in RUNTIME_CATEGORIES:
        cdir = ART_DIR / cat
        if not cdir.exists():
            continue
        for p in sorted(cdir.rglob("*.png")):
            sub = p.relative_to(ART_DIR / "runtime" / "sprites-override").as_posix()
            record(p, f"runtime/{sub}")

    # 4. Essential units + weapons (including merui & merui-weapon-heat.png)
    units_dir = ART_DIR / "runtime" / "sprites-override" / "units"
    if units_dir.exists():
        for p in sorted(units_dir.rglob("*.png")):
            name = p.name.lower()
            if name.startswith(ESSENTIAL_UNIT_PREFIXES):
                sub = p.relative_to(ART_DIR / "runtime" / "sprites-override").as_posix()
                record(p, f"runtime/{sub}")

    # 5. Essential environment tiles
    env_dir = ART_DIR / "runtime" / "sprites-override" / "blocks" / "environment"
    if env_dir.exists():
        for fname in sorted(ESSENTIAL_ENV_FILES):
            ep = env_dir / fname
            if ep.exists():
                record(ep, f"runtime/blocks/environment/{fname}")

    # 6. Fluid & effect atlases (2 sheets + ATLAS-REGIONS.json)
    atlas_dir = ART_DIR / "atlas"
    if atlas_dir.exists():
        for p in sorted((atlas_dir / "sheets").glob("*.png")):
            record(p, f"atlas/sheets/{p.name}")
        am = atlas_dir / "ATLAS-REGIONS.json"
        if am.exists():
            record(am, "atlas/ATLAS-REGIONS.json")

    # Verify all 19 repaired combat textures exist in client/Assets/Art
    missing = [rel for rel in REQUIRED_REPAIRED_RELPATHS if not (CLIENT_ART_DIR / rel).exists()]
    if missing:
        raise SystemExit(f"ERROR: Missing required repaired combat textures: {missing}")

    manifest = {
        "schema": "tiangong-unity-art-sync-v1",
        "sourceSubmodule": "art",
        "syncedCount": len(synced),
        "copiedThisRun": copied_count,
        "totalBytes": total_bytes,
        "totalMiB": round(total_bytes / (1024 * 1024), 2),
        "repairedCombatAssetsVerified": len(REQUIRED_REPAIRED_RELPATHS),
        "entries": synced,
    }
    manifest_out = CLIENT_ART_DIR / "art_sync_manifest.json"
    manifest_out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "syncedCount": manifest["syncedCount"],
        "copiedThisRun": manifest["copiedThisRun"],
        "totalMiB": manifest["totalMiB"],
        "repairedCombatAssetsVerified": manifest["repairedCombatAssetsVerified"],
        "manifest": manifest_out.relative_to(ROOT).as_posix(),
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
