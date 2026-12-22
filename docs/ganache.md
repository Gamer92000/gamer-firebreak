# Root an Echo Dot (4th Generation) with clock

Use this guide for **Ganache, the Echo Dot (4th Generation) with clock, model
`AEOGN`**. It is Brownie's platform with a four-digit clock on the front: the
same MT8512 SoC, the same NAND UBI storage, the same two A/B slots, the same
Fire OS 6 and the same U-Boot — ganache's `uboot.img` is byte for byte the
image TECHO5's loaders were made for. `stock` puts back any of the six builds
firebreak lists, and `unlock` roots an Echo on the build it holds, userdata
kept. There is nothing to build: firebreak downloads the few pieces it needs,
each pinned by hash, and makes the rooted system image itself, on this
computer. Run it from a checkout of this repository, as `uv run firebreak`:
the firebreak on PyPI has no Ganache.

The route is the one written for Brownie, so **[the Brownie
guide](brownie.md) is the detailed reference** for the soldered USB
connection, the host preparation, what firebreak downloads, the connection
check and the step-by-step unlock. This page says what is different about
Ganache and, above all, what has not been checked.

> [!WARNING]
> **This route has not been run on a unit.** It is derived, not
> hardware-verified end to end. Its two loaders are TECHO5's, which ran on
> Ganache units; the rest of the route was derived from the payload diff
> between Brownie's and Ganache's U-Boot and has never run. No Ganache TWRP
> is published, so the route uses Brownie's recovery as a stand-in on the
> **unconfirmed** assumption that it is compatible with Ganache's `boot.img`.
> Read [What has not been checked](#what-has-not-been-checked) before you
> flash anything. Community supported: kept by its author, Gamer92000, not by
> firebreak's maintainer, who has not tested it. It needs a soldered USB
> connection, and one of the pads carries 12 V — read
> [Connect USB](brownie.md#connect-usb) in the Brownie guide first.

## What was read from the OTAs

The six builds ftvdb lists were each read whole, with firebreak's own reader,
on 2026-11-23 and 2026-11-26; the partition hashes are in
[ganache-partitions.csv](../firebreak/devices/ganache-partitions.csv). Every
Ganache OTA names itself `ganache_mt8512_nand`, as Brownie's do.

| Build | Fire OS | `boot` bytes | `boot` image shipped as |
| --- | --- | --- | --- |
| 6562 | 6.5.7.x | 10801152 | `NS6573` |
| 8149 | 6.5.7.x | 10801152 | `NS65741` |
| 8338 | 6.5.7.5 | 10805248 | `NS6575` |
| 8344 | 6.5.7.5 | 10805248 | `NS6575` |
| 8349 | 6.5.7.5 | 10805248 | `NS6575` |
| 8888 | 6.5.7.5 | 10805248 | `NS65751` |

- All six ship **one bootloader, one U-Boot and one TEE**, so only `boot` and
  `/system` change between them and the route has no firmware floor: it has no
  `Upgrade` step and writes no bootloader, as Brownie's does.
- `/system` is 124944384 bytes in every build, as Brownie's is. Ganache's
  `boot` is the smaller of the two, 10801152 or 10805248 bytes.
- **Ganache's images are not Brownie's.** Every signed image differs, though
  the layout is Brownie's: four `brhgptlk` copies of 237568 bytes, a `uboot`,
  three zeroed `reserve` partitions, and no `preloader` and no `lk`.
- The one U-Boot every build ships is 970752 bytes, SHA-256
  `bc79ebbe5df04b32994e8e388ebc8e53c2cd4bc415d21bd38b6e92b81848a164`; its FIT
  payload is 967160 bytes, SHA-256
  `a9737dc784ca59cf51cc6b8dee216f55d0bf7da8489d41d490a91dc2f4ad8347`. Every
  patch table under `assets/ganache` names that payload as the stock it was
  made for.

## What has been verified

- **The U-Boot is TECHO5's pinned image.** Ganache's `uboot.img` is byte for
  byte the image the hardware-verified `access` and `techo5b` loaders were
  made for; its hash above is the one TECHO5's installer checks.
- **The `access` loader's patches are TECHO5's, and they ran on a unit.** The
  two patched bytes firebreak's `access` table applies are exactly TECHO5's,
  and the patched payload hashes to
  `1142253fa6e8eb9498f69da3f928654f129c0f27d14746abc5471e307802a8bf`, the
  image TECHO5's `access` loader ran. TECHO5's project reports the Echo Dot 4th
  generation with clock on three units, so the loader stage is hardware-backed.
- **The derivation method reproduces TECHO5's hashes.** The Brownie-to-Ganache
  patch mapping was checked by applying it to TECHO5's `access` and `techo5b`
  patches and getting TECHO5's expected patched-payload hashes back exactly
  (`1142253f…` and `94b855b1…`). The injected code was re-encoded and checked
  by disassembly.

## What has not been checked

These are the open questions a unit has to answer. None has been probed on a
Ganache.

- **The recovery.** No Ganache TWRP is published. The route downloads
  **Brownie's** recovery tree (daemon, policy tool, UBI helper and the
  recovery itself) and writes it to slot B, on the assumption — never
  confirmed — that Brownie's ramdisk and recovery image boot on Ganache's
  `boot.img`. If they do not, slot B will not start TWRP and the route stops
  there. A Ganache TWRP would have to be built instead.
- **The other three loaders.** `select-a`, `recovery-b` and `root-a` were
  derived from the Brownie-to-Ganache payload diff (offsets, re-encoded
  injected code, device-name strings). Their patched-payload hashes are
  recorded, but they have never run on a unit.
- **The device-name strings.** The fastboot product names `ganache-bcb-1` and
  `ganache-rec-11` were derived from Brownie's (same seven characters,
  `ganache-` in place of `brownie-`). The recovery loader's product answer has
  to confirm them on a unit.
- **The recovery configuration.** A Ganache `boot.img` FIT carries a different
  configuration per board revision (pvt, dvt, evt, hvt, mp). The route is set
  provisionally to `ganache-mt8512-nand-pvt-recovery`; read the unit's FIT and
  set it to the configuration the unit's stock tree boots before flashing.
- **The volume-up GPIO.** The button hook in `root-a` reads the volume-up key
  on the GPIO Brownie uses, pin 40 (`KPROW0`). It was never probed on a
  Ganache; if Ganache wires it elsewhere, the hook will not see the button.
- **The eFuse and the volume limits.** Ganache's eFuse values were not read,
  so the anti-rollback check and the slot-B size limits the route trusts are
  Brownie's, not re-confirmed on a Ganache.

## The route

The same shape as Brownie's, through the bootloader's USB loader over the
soldered connection:

1. the `access` loader starts in RAM and reports what the Echo is;
2. `select-a` keeps slot A selected;
3. the TWRP is written to slot B;
4. `recovery-b` selects slot B and asks stock U-Boot for its recovery;
5. the Echo restarts into TWRP, backs up slot A, slot B and the boot metadata;
6. the rooted system image is built on the computer and written to slot A,
   with slot A's stock boot image and the rooted bootloader (`root-a`, which
   carries the button hook);
7. `select-a` selects slot A and the Echo restarts into rooted Fire OS.

`stock` puts Amazon's build back on both slots and takes TWRP out, keeping
userdata, as Brownie's does.

**The button hook needs the soldered connection and a power cycle**, and
afterwards Volume Up is held from before the power goes on until TWRP answers
to enter the recovery. [The Brownie guide](brownie.md#the-button-hook) has the
details; treat them as unconfirmed for Ganache until a unit confirms the GPIO.

## The clock

Ganache adds a four-digit clock on the front, driven by its own LED chip — a
TI LP5036 at I²C address `0x30` on the revision trees firebreak read (an
IS31FL3246 at `0x30` or an AW21036 at `0x34` by board) — beside the ring's
chip, which is board-dependent (LP5036, IS31FL3246 or AW21036). Stock's
`displayd` writes whole frames to the clock chip and shows the time, alarms
and marquee text.

This is a hardware difference, not a route difference: rooting does not touch
the clock, and `stock` puts the stock software back as it was. It is worth
knowing only because it is what makes Ganache a device of its own, and because
anything that later drives the LEDs on this Echo has to leave the clock chip
`0x30` to `displayd` alone.

## Before you flash

- [ ] Read [the Brownie guide](brownie.md), especially
      [Connect USB](brownie.md#connect-usb): one of the pads carries **12 V**
      and will destroy the Echo if it is mistaken for data.
- [ ] Confirm the unit's board revision and read its `boot.img` FIT, so the
      `recovery_config` is set to the configuration that unit's stock tree
      boots.
- [ ] Back the Echo up. The route writes slot A's system, boot and bootloader;
      `unlock` keeps userdata, but a wrong recovery configuration or an
      incompatible Brownie TWRP can leave the Echo without a working recovery.
- [ ] Accept that the recovery stage is unconfirmed: if Brownie's TWRP does not
      boot on this unit, the route stops at slot B and nothing after it runs.
- [ ] Have the serial to hand (`--serial`), as the loader stage watches for the
      preloader window.

[What has run on an Echo](brownie.md#what-has-run-on-an-echo) in the Brownie
guide is the reference for what the same shape of route does when it works.
For Ganache, nothing past the two loaders has run yet; this page will be
updated as a unit confirms each stage.