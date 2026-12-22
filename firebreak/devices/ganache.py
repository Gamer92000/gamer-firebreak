"""The Echo Dot with Clock (4th Generation), model AEOGN, codename `ganache`.

A second variant of Brownie's MT8512 NAND platform: the same SoC, the same NAND/UBI
storage, the same two A/B slots, the same Fire OS 6, and the same U-Boot — ganache's
uboot.img is TECHO5's pinned image, byte for byte the one the hardware-verified
`access` and `techo5b` loaders were made for. What ganache adds over Brownie is the
four-digit clock driven by a TI LP5036 (`displayd`), a separate chip from the ring.

The route below ran end to end on one ganache on 2026-12-22 (Fire OS 6.5.7.5/8349,
slot A): `access`, `select-a`, `recovery-b`, Brownie's TWRP in slot B, the rooted
system image and `root-a` all worked, and the Echo restarted into rooted Fire OS with
the layer. `stock` has not run on a ganache, and neither have the other five builds.
The clock display is lost for now: it no longer shows the time after the install, and
why is not yet known. Read docs/ganache.md before flashing.

Two things are still open and are marked where they stand:

* No TWRP for ganache has been published. The recovery source below is Brownie's; it
  booted on the 8349 unit that ran the route with `recovery_product="brownie"`, but it
  has not run on another build or board revision, and a ganache TWRP would be better.
* The volume-up GPIO the button hook reads is assumed to be Brownie's pin 40 (KPROW0).
  The route that ran restarted through the loader, so the hook has not been tried on a
  ganache.
"""

from __future__ import annotations

import dataclasses
import pathlib

from firebreak.cache import CACHE, Download
from firebreak.devices.authors import GAMER92000
from firebreak.devices.cannoli import Backup, LoadRam, Repack
from firebreak.plugin import (
    Device,
    DeviceConfig,
    FastbootFlash,
    Feature,
    FireOs6,
    Nand,
    Reboot,
    Target,
    Unlock,
    Write,
)
from firebreak.states import State
from firebreak.targets import FIREOS6, STOCK
from firebreak.updates import cdn_ota

BCB = "ganache-bcb-1"
# The boot image of every build ftvdb lists, by build number: the size and the SHA-256
# of each, as docs/devices.md read them. Hashing slot A's boot image against these tells
# what the Echo holds. Read from firebreak/devices/ganache-partitions.csv.
BOOT = {
    "6562": (
        10801152,
        "89ed61c09a8b2ccb691e7a6e2cbc4cf93415359883ad9710661409a885013784",
    ),
    "8149": (
        10801152,
        "fac08d455f5ac1e4cead975396dd1e6b80cd40b84130d70e517e0d5f7806518a",
    ),
    "8338": (
        10805248,
        "d6793a9b3b6a085689ec764baaecbf4b4ab66bc8310e8a1219bd751dc3c3589b",
    ),
    "8344": (
        10805248,
        "b3088cdc96f29b2519f6fafdd6ca3e827baeb16027a79a194203085ae3f43721",
    ),
    "8349": (
        10805248,
        "58c01955a014c6d06a9aa80772b5023fca729920cffe85a7c177b7020329427e",
    ),
    "8888": (
        10805248,
        "0cf15ba95a146991e9b1b070553abe868776fbb57ecf848dfd2878e1824cd54b",
    ),
}
# Stock U-Boot resizes both boot volumes to 50 erase blocks at every boot, and attaches
# UBI with 4 KiB pages, so a block holds 253952 bytes: read from Brownie's 8349 U-Boot's
# code (the same U-Boot), and what the Echo's access loader reported for boot_a and
# boot_b. Confirmed on the unit that ran the route (2026-12-22): boot_a and boot_b were
# written and read back within it.
BOOT_VOLUME = 50 * 0x3E000
BUILD = "8349"
# No ganache build is marked verified: `stock` has not put a build back on a ganache
# yet, and the unlock has run on 8349 only (2026-12-22). So every build reads "not yet
# verified on hardware" and the first run asks to confirm.
BUILDS = {
    "6562": cdn_ota(
        path="2026/5/22/7c0dc126-dfd6-467d-adfe-59ccc44db28f/"
        "update-kindle-ganache_mt8512_nand-NS6573_user_6562_0012853027460.bin",
        sha256="0b990ae3ca466ee166bfacc6c803a1f29337825086bf3733981e886a4fcf91cd",
    ),
    "8149": cdn_ota(
        path="2026/9/29/052292e2-bb76-493f-bbc2-0a90714b6822/"
        "update-kindle-ganache_mt8512_nand-NS65741_user_8149_0013222532484.bin",
        sha256="f554fbef165ab9cec932cd8f8de3ba473ce4c229b9b2932902a4bfedafa5ac9b",
    ),
    "8338": cdn_ota(
        path="2026/10/14/8fc36a60-f7ed-4fab-bf6d-4c0469ffa406/"
        "update-kindle-ganache_mt8512_nand-NS6575_user_8338_0013323244164.bin",
        sha256="40c7be381eb6ae59d01eba7fd4121d638c96b1c7629afd158905bd4e60fda47d",
    ),
    "8344": cdn_ota(
        path="2026/10/21/242d5f1f-d903-4634-830d-49ce6b2584b6/"
        "update-kindle-ganache_mt8512_nand-NS6575_user_8344_0013323245700.bin",
        sha256="4aa5b581b8c79eb8c23b1a9d71a609ddada2cfab37ad04f8bca109bed9fbe6a3",
    ),
    "8349": cdn_ota(
        path="2026/10/27/4d8aa44f-abb6-43b6-bb1a-67c3960ef3dd/"
        "update-kindle-ganache_mt8512_nand-NS6575_user_8349_0013323246980.bin",
        sha256="c8530e574c681c6eb6eec18d0a9395845c9b6457304d18b0545c0feeec04683d",
    ),
    "8888": cdn_ota(
        path="2026/11/25/4224a151-aaa7-4429-89b5-9ae8fb983b3e/"
        "update-kindle-ganache_mt8512_nand-NS65751_user_8888_0013759592580.bin",
        sha256="a1effbf8aff12820c599cbb79b5e5001c6fd83abbb22e8f97aab2069554ad45e",
    ),
}
# What the access loader will report for slot B, which stops a run before anything is
# flashed where it differs: both as the Echo's access loader reported them. NOT
# RE-CONFIRMED on a ganache.
LIMITS = {"boot_b": BOOT_VOLUME, "uboot_b": 0xF8000}
# The sha256 of the U-Boot payload inside that OTA's uboot.img, which every patch table
# under assets/ganache names as the stock it was made for. ganache's uboot.img is
# TECHO5's pinned image (bc79ebbe...), whose payload is this.
PAYLOAD = "a9737dc784ca59cf51cc6b8dee216f55d0bf7da8489d41d490a91dc2f4ad8347"
# What the recovery loader answers once stock U-Boot's own `bcb write` returned 0 and
# its own `idme bootmode 3` did too: one character for each. The device-name strings
# were derived from Brownie's (same seven characters, `ganache-` in place of
# `brownie-`); this is an assumption the recovery loader's product answer has to
# confirm on a unit.
REC = "ganache-rec-11"
RELEASE = "recovery-2026-12-06/"
# What the bootloader checks against the eFuse before it starts an image, by what holds
# it: the volumes of each kind on the Echo. It refuses an image whose version is below
# the eFuse's, and raises the eFuse's to any image's that is higher, so an image of a
# kind is written only where the Echo's declares no higher version. Brownie's checks
# its TEE and its U-Boot; the route writes no TEE and no bootloader. NOT RE-CONFIRMED
# on a ganache, whose eFuse values were not read.
ROLLBACK = {"U-Boot": ("uboot_a", "uboot_b")}
# The system image of each build's OTA, as its volume takes it: the size and the SHA-256
# of each. Read from firebreak/devices/ganache-partitions.csv.
ROOTFS = {
    "6562": (
        124944384,
        "cd28053df499bfc06c55339bb8d87ba65674a14753377c94ca2a13f01d3c1aab",
    ),
    "8149": (
        124944384,
        "b1d038e5fcd7639c48feb99d799f7e64872dbb65d1ebff161a96c4f071ed86e2",
    ),
    "8338": (
        124944384,
        "df6ccd98d0332f89a418360f1fa1fc89a06c73b21339ccc41f3261724fde156b",
    ),
    "8344": (
        124944384,
        "6d4ce98e39087a1218b17d45f9e255f6e479ffbdb0e60d3740480081245bdef7",
    ),
    "8349": (
        124944384,
        "d25104f528ef0cbfafa12e50ee4c8df3d181244908f3a9748b8347205acb2d45",
    ),
    "8888": (
        124944384,
        "168bf64d725516af35381cec68eabda090dad8f8bd137ec905e4e13bcc7eed85",
    ),
}
SOLDERED_USB = (
    "This Echo's bootloader has its USB loader reached over wires soldered to its"
    " board, as Brownie's does. Its pads carry 12 V on one of them: read docs/ganache.md"
    " before soldering. A step that needs the loader asks for the Echo's power to be cut"
    " and connected again while firebreak listens for it."
)
GANACHE = Device(
    features=frozenset({Feature.AB_SLOTS, Feature.UBI}),
    models=frozenset({"AEOGN"}),
    name="ganache",
    product="ganache",
    short_gesture=SOLDERED_USB,
    title="Echo Dot (4th Generation) with clock",
    # No TWRP for ganache has been published. The recovery source below is Brownie's;
    # it booted on the 8349 unit that ran the route, but has not run on another build
    # or board revision.
    twrp_models=frozenset(),
    unlock_keeps_misc=True,
)
# The loader images this route makes for ganache, each by its table under
# `assets/ganache`. The recovery loader is started in the RAM, as the slot loaders are:
# nothing of this route goes into `uboot_b`. `root-a` carries a button hook,
# `uboot_button.S` beside its table: a held volume up button makes stock U-Boot answer
# its own boot mode 8, in which it boots slot B's recovery. All ran on one unit on
# 2026-12-22 (Fire OS 6.5.7.5/8349); the button hook itself has not been tried.
TABLES = {
    "access": "access",
    "recovery-b": "recovery-b",
    "select-a": "select-a",
    "uboot_a": "root-a",
}
# What the route needs of the 8349 OTA, read from its payload with firebreak's own
# reader. All six builds ship one bootloader, one U-Boot and one TEE; what an Echo on
# older firmware carries, nothing has read.
NAND = Nand(
    assets=pathlib.Path(__file__).resolve().parents[1] / "assets" / "ganache",
    boot=BOOT,
    boot_limit=BOOT_VOLUME,
    bootloader=(),
    bootloader_ask="",
    efuse_ask="",
    fstab="fstab.mt8512",
    images={"boot_a": "boot.img", "system_a": "system.img", "uboot_a": "uboot.img"},
    # ganache's Nand.key is the `key-dev` of its brhgptlk FIT (the same key whose
    # signature the uboot.img checks against); read from firmware/ganache, not Brownie's.
    key=(
        int(
            "b5d992f33245fdad535371f72ee96b0bae8c7f70898d6153e98206989c53ec717b"
            "77efe7c5e6ab4637c7c25974e92e0a863158d3e95c6f27a764ff890db52c2c70"
            "4ce01f3f3d1b95008c0f4a460d8e331a5f44d54754da5a1dd4a14d9116b9ef7"
            "5c43a71bca702316789d49421ca8fae42646d5b3750a3ac3f4e35084371b257"
            "38e5985d3926ef5ab3add811b6a1c46f0bae263834625c4c55bb49a81550cd17"
            "a5befae420b682a73e447ab39207cd90f499502a5dc678539acd7c09f2b9b6e"
            "6954a5faa388552bb787f17bea1b60d577a441c22ef6dd909f6285f384f06191f"
            "d3973e557c2f67bb5e08d1419712a5c6db6263279d9dc3a7212fa00dfcab3b73",
            16,
        ),
        65537,
    ),
    limits=LIMITS,
    # The recovery loader is started in the RAM and embeds no boot command, so it has no
    # size for firebreak to replace.
    load=b"",
    made=CACHE / "ganache-made",
    order=(),
    parts=CACHE / f"ganache-parts-{BUILD}",
    prerequisites={},
    product="ganache",
    # Brownie's TWRP, the stand-in recovery, reports Brownie's product in
    # `ro.product.device`; confirmed on the unit that ran the route, which needed
    # this to pass.
    recovery_product="brownie",
    ramdisk_rc="init.recovery.mt8512.rc",
    recipes=TABLES,
    # The recovery configuration this Echo's boot.img FIT carries depends on its board
    # revision (pvt/dvt/evt/hvt/mp all appear in the ganache FIT). Brownie is a PVT board
    # and boots its -pvt-recovery; ganache's default configuration is
    # `ganache-mt8512-nand`. `ganache-mt8512-nand-pvt-recovery` booted on the PVT unit
    # that ran the route (2026-12-22); read another unit's FIT and set this to the
    # configuration its stock tree boots before flashing.
    recovery_config=b"ganache-mt8512-nand-pvt-recovery\0",
    rollback=ROLLBACK,
    stock={
        "boot_a": BOOT[BUILD],
        "system_a": ROOTFS[BUILD],
        "uboot_a": (
            970752,
            "bc79ebbe5df04b32994e8e388ebc8e53c2cd4bc415d21bd38b6e92b81848a164",
        ),
    },
    system_limit=124944384,
)


# All four come from Brownie's own release, none from a ganache one (there is none):
# the daemon, the policy tool and the UBI helper hold Cannoli's programs byte for byte,
# packed again by Brownie's tree under names of their own. USED AS A STAND-IN for the
# ganache recovery until a ganache TWRP is published; it booted on the 8349 unit that
# ran the route on 2026-12-22, but has not run on another build or board revision.
TREE = "https://github.com/Gamer92000/twrp_device_amazon_brownie/releases/download/"
ADBD = Download(
    directory="brownie-adbd-8c38b2eb",
    name="brownie-adbd-8c38b2eb.zip",
    root="",
    sha256="af43539de4b110e54e79008a1e2c5fdebf710ed93d43206db5085199b99d528c",
    size=423863,
    url=TREE + RELEASE + "brownie-adbd-8c38b2eb.zip",
)
RECOVERY = Download(
    directory="twrp-brownie-3.7.0_9-0-2026-12-06",
    name="twrp-brownie-3.7.0_9-0-2026-12-06.zip",
    root="",
    sha256="86cc819d56fa5661735909558f7776ea207f4c576204dc1ad903a4080b905e3d",
    size=8348874,
    url=TREE + RELEASE + "twrp-brownie-3.7.0_9-0-2026-12-06.zip",
)
TOOLS = Download(
    directory="brownie-tools-0ff82b74",
    name="brownie-tools-0ff82b74.zip",
    root="",
    sha256="31909aedc0698392e7140b2c025e030803b69f76076de9e6ebe5881586468a82",
    size=163914,
    url=TREE + RELEASE + "brownie-tools-0ff82b74.zip",
)

UBIVOL = Download(
    name="ubivol.img",
    sha256="8b9aa06adf53a6d6eee3e76a91dbfcc14c4a5990186df1283d2f158341041eff",
    size=406036,
    url=TREE + RELEASE + "ubivol.img",
)
BL2_GANACHE_V1_0_0 = Unlock(
    author=GAMER92000,
    device=GANACHE,
    family="bl2",
    files={"adbd": ADBD, "tools": TOOLS, "ubivol": UBIVOL},
    plan=(
        LoadRam(image="access", product="ganache"),
        LoadRam(image="select-a", label="keep slot A selected", product=BCB),
        FastbootFlash(image="boot_b", label="write TWRP to slot B", target="boot_b"),
        LoadRam(
            image="recovery-b",
            label="select slot B and ask stock for its recovery",
            product=REC,
        ),
        Reboot(label="restart into slot B's TWRP"),
        Backup(),
        Repack(),
        Write(image="system_a", label="write the rooted system", target="system_a"),
        Write(image="boot_a", label="write slot A's stock boot image", target="boot_a"),
        Write(
            image="uboot_a", label="write slot A's rooted bootloader", target="uboot_a"
        ),
        LoadRam(image="select-a", label="select slot A", product=BCB),
        Reboot(label="restart into rooted Fire OS"),
    ),
    requires=frozenset({Feature.AB_SLOTS, Feature.UBI}),
    source=RECOVERY,
    version="1.0.0",
)


CONFIG = DeviceConfig(
    adb_off_builds=frozenset(BUILDS),
    builds=BUILDS,
    default_build=BUILD,
    default_target=FIREOS6,
    device=GANACHE,
    loader_unlock=BL2_GANACHE_V1_0_0,
    targets=(
        Target(
            device=GANACHE,
            goal=State.STOCK_BOOTED,
            installs=FireOs6(build=None),
            name=STOCK,
            summary=f"Amazon's Fire OS BUILD, {BUILD} when left out, put back on both"
            " slots, TWRP gone, keeping userdata, as Brownie's route does; needs the"
            " soldered USB connection.",
            unlock=None,
        ),
        Target(
            device=GANACHE,
            goal=State.UNLOCKED_BOOTED,
            installs=FireOs6(build=BUILD),
            name=FIREOS6,
            summary="root adb on the Fire OS 6 an Echo holds, in place where firebreak"
            " lists it, keeping its setup; firebreak makes the rooted system image"
            " itself, with TWRP in slot B, as it does for Brownie.",
            unlock=BL2_GANACHE_V1_0_0,
        ),
    ),
)


def nand(*, build: str = BUILD) -> Nand:
    """Give the route's table of `build`.

    Returns:
        The default build's table itself, or a copy of it with another build's boot
        image, system and directory of images, as the six ship one U-Boot.

    """
    if build == BUILD:
        return NAND
    return dataclasses.replace(
        NAND,
        parts=NAND.parts.with_name(f"ganache-parts-{build}"),
        stock={**NAND.stock, "boot_a": BOOT[build], "system_a": ROOTFS[build]},
    )
