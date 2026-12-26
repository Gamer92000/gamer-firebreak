"""The Echo Pop (1st Generation, 2023), model AEOCO, codename `churro`.

A MediaTek MT8519 NAND Echo — the SoC Cannoli's is — with UBI storage, two A/B
slots, Fire OS 6 and its own U-Boot. It carries Cannoli's partition layout,
`scp` and `mcupm` included, but every image it ships is its own, and its
`uboot.img` is not the image any other route's loaders were made for.

The route below ran end to end on one churro on 2026-12-25 (Fire OS
6.5.7.5/8349, slot A): `access`, `select-a` and `recovery-b` started in RAM,
Cannoli's TWRP repacked for churro booted in slot B, the rooted system image
was built with the layer, `system_a`, `boot_a` and `uboot_a` were written and
read back, and the Echo restarted into rooted Fire OS 6.5.7.5 with root adb.
The `access` loader — TECHO5's recipe against churro's own U-Boot, plus the
two flash-lock bypasses — had already answered fastboot (1949:0690) read-only
on 2026-12-24. `stock` has not run on a churro, and neither have the other
five builds. Read docs/churro.md before flashing.

Three things are open and are marked where they stand:

* No TWRP for churro has been published. The recovery source below is
  Cannoli's; it is repacked with churro's own USB init and bind scripts and
  fitted under U-Boot's `bootimage_size` read limit (`BOOT_READ=0xC1C000`),
  and reports `ro.product.device=cannoli`. It booted on the 8349 unit that ran
  the route, but has not run on another build or board revision.
* `root-a` carries no button hook. Ganache's reads the volume-up key on a GPIO
  stock U-Boot watches; churro's volume-up key sits behind a CPLD on I²C, so a
  held button cannot make its stock U-Boot answer its boot mode 8, and getting
  back into TWRP after rooting is still an open question: the route that ran
  restarted through the loader, so the hook has not been tried.
* The stock U-Boot's "command restricted" check was left in place: the two
  flash-lock bypasses were enough for the `access` loader to run on the unit,
  and no table patches the check further. The route did not meet "command
  restricted"; if a later stage does, that check is where to look — Ganache's
  `access` table neutralises its equivalent.
"""

from __future__ import annotations

import dataclasses
import pathlib

from firebreak.cache import CACHE
from firebreak.devices.authors import GAMER92000
from firebreak.devices.cannoli import (
    ADBD,
    RECOVERY,
    TOOLS,
    UBIVOL,
    Backup,
    LoadRam,
    Repack,
)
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

# What the slot loaders answer `getvar product` once their BCB write returned 0:
# the marker the injected code writes a `1` into. Derived from Ganache's, one
# character shorter (`churro-` in place of `ganache-`), so the marker's `?` sits
# one byte earlier; never confirmed on a unit.
BCB = "churro-bcb-1"
# The boot image of every build ftvdb lists, by build number: the size and the SHA-256
# of each, as docs/devices.md read them. Hashing slot A's boot image against these tells
# what the Echo holds. Read from firebreak/devices/churro-partitions.csv.
BOOT = {
    "6562": (
        10190848,
        "09cc845ca0aa4d0979688eced70d42186ba8d87a3e63edf29a9a74976c2d88d0",
    ),
    "8149": (
        10190848,
        "2629fc5405f2c4ef629aa09903f185fd763b04d4675a9e38e751ef3f2afc432c",
    ),
    "8338": (
        10194944,
        "81853bd77b13a5a5b9302581f5543b43be94b812c7f9ef695a50ea42bc86649f",
    ),
    "8344": (
        10194944,
        "e576b39a827ff2e093a84755d09ebcb15579fa27cc59f3601eac086a44316345",
    ),
    "8349": (
        10194944,
        "5170eb5c507923cbce8a2c068c55eff9a0784857c0c3fce35bf49dfc3fe66cfb",
    ),
    "8888": (
        10194944,
        "5925cde0dea518b90320bf54aeb07ca3ed9fba66fe1872b47983dc1621399a71",
    ),
}
# What churro's U-Boot reads of the boot volume into RAM: its initcall sets
# `bootimage_size` to 0xc1c000 (12697600 bytes), 983040 less than the volume, and
# `boot_rd_img` reads only that many bytes before `bootm` parses the FIT. A recovery
# image larger than this is cut short, its ramdisk hash fails, and the slot is
# abandoned after its tries.
BOOT_READ = 0xC1C000
# The boot volume of both slots, 13676544 bytes (0xD0B000), and the U-Boot
# volume's, 1032192 (0xFC000): read from churro's U-Boot volume table, as
# TECHO5's install-churro analysis reads them, and confirmed by the access
# loader's `partition-size:boot_b` and `partition-size:uboot_b` answers.
BOOT_VOLUME = 13676544
BUILD = "8349"
# No churro build is marked verified: `stock` has not put a build back on a churro
# yet, and the unlock has run on 8349 only (2026-12-25). So every build reads
# "not yet verified on hardware" and the first run asks to confirm.
BUILDS = {
    "6562": cdn_ota(
        path="2026/5/22/72a44f6f-4e54-4587-bdc7-171f16fc1f0c/"
        "update-kindle-churro-NS6573_user_6562_0012853027460.bin",
        sha256="40994221eaa1d1f1815968152bca0220a34b7fa5b59ac8965213f847abdc504b",
    ),
    "8149": cdn_ota(
        path="2026/9/29/65ef4690-712f-4c78-86db-2e26a1704159/"
        "update-kindle-churro-NS65741_user_8149_0013222532484.bin",
        sha256="a5949c4adab00bb64259c114d494c3b152ee643bd0cfe3f6ab4e228a8e494945",
    ),
    "8338": cdn_ota(
        path="2026/10/14/050fa7c7-31b5-4768-ba0c-3b0f40b584d8/"
        "update-kindle-churro-NS6575_user_8338_0013323244164.bin",
        sha256="7b9a0a7bf284b4268f42faf2fc5b3e60f841de99731357921553d9a5d8cc524e",
    ),
    "8344": cdn_ota(
        path="2026/10/21/7a6c663d-5ac0-46ea-9793-90f92ea6bdca/"
        "update-kindle-churro-NS6575_user_8344_0013323245700.bin",
        sha256="7a8d3014f326f3d525a805142dd07d9a0aa46c716e77b36d4015810cb9b3bcae",
    ),
    "8349": cdn_ota(
        path="2026/10/27/80efe80e-8e0b-4378-9d68-9fe17ff61f68/"
        "update-kindle-churro-NS6575_user_8349_0013323246980.bin",
        sha256="46ea04f79755d3745f1d93863847d6f70ac5b96905e867a2d1362873e52a389e",
    ),
    "8888": cdn_ota(
        path="2026/11/25/a9d37e2f-8484-4904-8db1-a256f0099430/"
        "update-kindle-churro-NS65751_user_8888_0013759592580.bin",
        sha256="3fa6a6ecc26392e56e3b84df0cd78fba9709a5c4c6f266e0dc1725ed8e906872",
    ),
}
DEBUG_PADS = (
    "This Echo has no USB port: its bootloader's loader is reached over the seven"
    " pads of the small power/debug board at its back, under the rubber ring."
    " Solder or pogo-pin D+ (pad 2, the green wire), D- (pad 3, the white wire)"
    " and ground (pin 5) to a USB cable, and leave pads 1, 4, 6 and 7 alone;"
    " no 12 V has been reported on these pads, but check with a meter before"
    " connecting anything. The Echo runs from its own adapter. At power-on its"
    " bootloader shows itself as 0e8d:2000 for about a second, with no button"
    " held: that is the window firebreak uploads the loader through. A step that"
    " needs the loader asks for the Echo's power to be cut and connected again"
    " while firebreak listens for it."
)
CHURRO = Device(
    features=frozenset({Feature.AB_SLOTS, Feature.UBI}),
    models=frozenset({"AEOCO"}),
    name="churro",
    product="churro",
    short_gesture=DEBUG_PADS,
    title="Echo Pop (1st Generation, 2023)",
    # No TWRP for churro has been published. The recovery source below is
    # Cannoli's, repacked with churro's own USB init; it reports
    # `ro.product.device=cannoli`, and booted on the 8349 unit that ran the route
    # on 2026-12-25, but has not run on another build or board revision.
    twrp_models=frozenset(),
    unlock_keeps_misc=True,
)
# What the access loader will report for slot B, which stops a run before anything is
# flashed where it differs. Read from churro's U-Boot volume table, not from an Echo's
# loader report, which churro's loader does not give (see BOOT_VOLUME). NOT CONFIRMED
# on a unit.
LIMITS = {"boot_b": BOOT_VOLUME, "uboot_b": 1032192}
# The sha256 of the U-Boot payload inside the uboot.img every build ships (987136
# bytes, 1d521557…), which every patch table under assets/churro names as the stock it
# was made for.
PAYLOAD = "049031e1284c5d3a3b6a8df7c6e5a3e2428263004116ad0e8ac58f59cdfdc313"
# What the recovery loader answers once stock U-Boot's own `bcb write` returned 0 and
# its own `idme bootmode 3` did too: one character for each. Derived from Ganache's,
# one character shorter; an assumption the recovery loader's product answer has to
# confirm on a unit.
REC = "churro-rec-11"
# All four come from Cannoli's own release, none from a churro one (there is none):
# the recovery, the daemon, the tool that patches its SELinux policy and the UBI
# helper hold Cannoli's programs, packed again for churro by firebreak's own packer
# with churro's USB init and bind scripts. USED AS A STAND-IN for the churro
# recovery until a churro TWRP is published; it booted on one churro on 2026-12-25.
BL2_CHURRO_V1_0_0 = Unlock(
    author=GAMER92000,
    device=CHURRO,
    family="bl2",
    files={"adbd": ADBD, "tools": TOOLS, "ubivol": UBIVOL},
    plan=(
        LoadRam(image="access", product="churro"),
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
    device=CHURRO,
    loader_unlock=BL2_CHURRO_V1_0_0,
    targets=(
        Target(
            device=CHURRO,
            goal=State.STOCK_BOOTED,
            installs=FireOs6(build=None),
            name=STOCK,
            summary=f"Amazon's Fire OS BUILD, {BUILD} when left out, put back on both"
            " slots, TWRP gone, keeping userdata, as Ganache's route does; needs the"
            " debug pads connected.",
            unlock=None,
        ),
        Target(
            device=CHURRO,
            goal=State.UNLOCKED_BOOTED,
            installs=FireOs6(build=BUILD),
            name=FIREOS6,
            summary="root adb on the Fire OS 6 an Echo holds, in place where firebreak"
            " lists it, keeping its setup; firebreak makes the rooted system image"
            " itself, with TWRP in slot B, as it does for Ganache.",
            unlock=BL2_CHURRO_V1_0_0,
        ),
    ),
)
# What the bootloader checks against the eFuse before it starts an image, by what holds
# it. churro's U-Boot FIT declares anti-rollback version 2, read from the 8349 OTA's
# uboot.img, which all six builds ship unchanged; the eFuse values were not read on a
# unit, so this is the FIT's declaration, not the Echo's. The route writes no TEE.
ROLLBACK = {"U-Boot": ("uboot_a", "uboot_b")}
# The system image of each build's OTA, as its volume takes it: the size and the SHA-256
# of each. Read from firebreak/devices/churro-partitions.csv.
ROOTFS = {
    "6562": (
        131088384,
        "ccf5d534009ab58695619dc3e0b88009ac834e62aca9340b9acaea645a1d540e",
    ),
    "8149": (
        131088384,
        "14417787f3aa852fd54aab5f105074a7c39f04f5a59d4db76c7f076742d15491",
    ),
    "8338": (
        131088384,
        "1233aafaff1ba328fc2f113ca9b4696561b9a71ad9d391738904a249de8e33fd",
    ),
    "8344": (
        131088384,
        "85b42d1fef63196d45f8df7ee5ff8a7fc82d582d3d1b114e4f6f0581746c5fa9",
    ),
    "8349": (
        131088384,
        "cf1cd8165b9c3664c1d53bfc290ced2d5084b88e5faf0b939c8e9f7ae3cc9d65",
    ),
    "8888": (
        131088384,
        "7d88f4db6e4e0b384161550c43658526d6853e8a666c885eab273ced19ed0efc",
    ),
}


# The loader images this route makes for churro, each by its table under
# `assets/churro`. The recovery loader is started in the RAM, as the slot
# loaders are: nothing of this route goes into `uboot_b`. All four ran on one
# unit on 2026-12-25 (the `access` loader read-only on 2026-12-24 first).
# `root-a` carries no button hook: churro's volume-up key sits behind a CPLD on
# I²C, not on a GPIO stock U-Boot reads.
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
    assets=pathlib.Path(__file__).resolve().parents[1] / "assets" / "churro",
    boot=BOOT,
    boot_limit=BOOT_READ,
    bootloader=(),
    bootloader_ask="",
    efuse_ask="",
    fstab="fstab.mt8519",
    images={"boot_a": "boot.img", "system_a": "system.img", "uboot_a": "uboot.img"},
    # churro's Nand.key is the `key-fit` of its brhgptlk FIT (the same key whose
    # signature the uboot.img checks against); read from the 8349 OTA's brhgptlk_0,
    # not Cannoli's, though the two platforms share the SoC.
    key=(
        int(
            "b881281694668f54f60cc9fa9481e48545df1aa599f8e576d651af2c284f2a35"
            "95f91d5b0c8a7f5f9db8f96f3f27cb65233bdc6df1da4683365f1ebdb4ff1c41"
            "8eaab0f9881d540828f07c6c4e040ae84ada8f04545536c6923e19fd446dcfa4"
            "a41414bed57517abcba0d43def7bbec8f9f6bd8a186341e14faf79766c869229"
            "36f7f6dc0a2b6e5586c8472136b9e5632f925548ae902c262448520d7a30a87c"
            "a17b1b10924ecb034dc1dc30706d6516d967c8e799899536942d925146e75e57"
            "4e73d26556bc1e937814eb24606635a9d4e197a143d6d019365a54fdcdbc34df"
            "60058acea9c63247aeb0b7ed48356325f02d85b0fab11a92dee39faedc46e261",
            16,
        ),
        65537,
    ),
    limits=LIMITS,
    # The recovery loader is started in the RAM and embeds no boot command, so it has no
    # size for firebreak to replace.
    load=b"",
    made=CACHE / "churro-made",
    order=(),
    parts=CACHE / f"churro-parts-{BUILD}",
    prerequisites={},
    product="churro",
    # Cannoli's TWRP, the stand-in recovery, reports Cannoli's product in
    # `ro.product.device`; confirmed on no churro yet.
    ramdisk_drop=(
        "etc/python/",
        "sbin/bash",
        "sbin/etc/bash/",
        "sbin/nano",
        "sbin/etc/nano/",
        "sbin/etc/terminfo/",
    ),
    # The optional tools the TWRP ramdisk carries bring it over BOOT_READ; none is
    # needed to boot, reach adb or run the backup and repack. The Python stdlib has
    # no interpreter beside it, and nano's terminfo is only nano's.
    ramdisk_rc="init.recovery.mt8519.rc",
    # Cannoli's tree starts its light ring's script from this file. churro has no
    # ring, so the packer empties it and churro's own USB init takes the ramdisk's
    # USB start, as Ganache's empties Brownie's.
    recipes=TABLES,
    recovery_config=b"churro-pvt-recovery\0",
    # The recovery configuration churro's boot.img FIT carries is
    # `churro-pvt-recovery`, read from the 8349 OTA's FIT. Another unit's board
    # revision may carry another; read its FIT and set this before flashing.
    recovery_product="cannoli",
    rollback=ROLLBACK,
    stock={
        "boot_a": BOOT[BUILD],
        "system_a": ROOTFS[BUILD],
        "uboot_a": (
            987136,
            "1d521557b10e7dec02e15938f43ecb1531569c58c6239b823aa48f6ad9565f96",
        ),
    },
    system_limit=131088384,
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
        parts=NAND.parts.with_name(f"churro-parts-{build}"),
        stock={**NAND.stock, "boot_a": BOOT[build], "system_a": ROOTFS[build]},
    )
