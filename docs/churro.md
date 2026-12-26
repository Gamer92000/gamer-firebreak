# Root an Echo Pop (1st Generation)

Use this guide for **Churro, the Echo Pop (1st Generation, 2023), model
`AEOCO`**. It is a MediaTek MT8519 NAND Echo — the SoC Cannoli's is — with the
same UBI storage, the same two A/B slots and the same Fire OS 6, but its own
U-Boot and its own images. It carries Cannoli's partition layout, `scp` and
`mcupm` included. `stock` puts back any of the six builds firebreak lists, and
`unlock` roots an Echo on the build it holds, userdata kept. There is nothing
to build: firebreak downloads the few pieces it needs, each pinned by hash,
and makes the rooted system image itself, on this computer. Run it from a
checkout of this repository, as `uv run firebreak`: the firebreak on PyPI has
no Churro.

The route is the shape Ganache's ran, so **[the Ganache
guide](ganache.md) is the detailed reference** for the host preparation, what
firebreak downloads, the connection check and the step-by-step unlock. This
page says what is different about Churro and what has and has not been
checked.

> [!WARNING]
> **This route has run on one Churro (2026-12-25, Fire OS 6.5.7.5/8349,
> slot A)**, end to end: `unlock --device churro --overlay
> hassmic-churro-overlay.zip` rooted it, keeping userdata. No Churro TWRP is
> published, so the route uses Cannoli's recovery as a stand-in; it booted on
> that unit, repacked with Churro's own USB init and fitted under U-Boot's
> `bootimage_size` read limit (`BOOT_READ=0xC1C000`), and reports
> `ro.product.device=cannoli`. `root-a` carries no button hook. `stock` has
> not run on a Churro, and neither have the other five builds. Read [What has
> not been checked](#what-has-not-been-checked) before you flash anything.
> Community supported: kept by its author, Gamer92000, not by firebreak's
> maintainer, who has not tested it. It needs the debug pads connected — read
> [The pads](#the-pads) below first.

## What was read from the OTAs

The six builds ftvdb lists were each read whole, with firebreak's own reader,
on 2026-11-23 and 2026-11-26; the partition hashes are in
[churro-partitions.csv](../firebreak/devices/churro-partitions.csv). Every
Churro OTA names itself `churro`.

| Build | Fire OS | `boot` bytes | `boot` image shipped as |
| --- | --- | --- | --- |
| 6562 | 6.5.7.x | 10190848 | `NS6573` |
| 8149 | 6.5.7.x | 10190848 | `NS65741` |
| 8338 | 6.5.7.5 | 10194944 | `NS6575` |
| 8344 | 6.5.7.5 | 10194944 | `NS6575` |
| 8349 | 6.5.7.5 | 10194944 | `NS6575` |
| 8888 | 6.5.7.5 | 10194944 | `NS65751` |

- All six ship **one bootloader, one U-Boot and one TEE**, so only `boot` and
  `/system` change between them and the route has no firmware floor: it has no
  `Upgrade` step and writes no bootloader, as Ganache's does.
- `/system` is 131088384 bytes in every build, as Cannoli's is. Churro's
  `boot` is the smaller of the two, 10190848 or 10194944 bytes.
- **Churro's images are its own.** Every signed image differs from Cannoli's
  and Cheesecake's, though the layout is Cannoli's: four `brhgptlk` copies of
  249856 bytes, a `uboot`, three zeroed `reserve` partitions, and no
  `preloader` and no `lk`.
- The one U-Boot every build ships is 987136 bytes, SHA-256
  `1d521557b10e7dec02e15938f43ecb1531569c58c6239b823aa48f6ad9565f96`; its FIT
  payload is 982128 bytes, SHA-256
  `049031e1284c5d3a3b6a8df7c6e5a3e2428263004116ad0e8ac58f59cdfdc313`. Every
  patch table under `assets/churro` names that payload as the stock it was
  made for.

## What has been verified

- **The route ran on one Churro on 2026-12-25.** On a unit on Fire OS
  6.5.7.5 (8349, slot A), `unlock --device churro --overlay
  hassmic-churro-overlay.zip` went through all twelve steps: `access`,
  `select-a` and `recovery-b` started in RAM, Cannoli's TWRP repacked for
  Churro booted in slot B and backed up slot A, slot B and misc, the rooted
  system image was built with the layer, `system_a`, `boot_a` and `uboot_a`
  were written and read back, and the Echo restarted into rooted Fire OS
  6.5.7.5 with root adb. The layer was mounted on `/system` and hassmic ran
  from `/system/hassmic` in `u:r:hassmic:s0` under SELinux Enforcing, passed
  its self test and captured audio. Since then it is connected to Home
  Assistant, and voice works (2026-12-26).
- **The `access` loader ran read-only on 2026-12-24 first.** It was uploaded
  through the bootloader's download window — 0e8d:2000, about a second at
  power-on, with no button held — started in RAM and answered fastboot
  (1949:0690): `product=churro`, `version=0.4`, `current-slot=_a`,
  `slot-count=2`, `secure=yes`, `fastboot_locked=yes`,
  `serialno=SERIAL`, and `version-bootloader=U-Boot
  2019.04-tfffffff`, the marker the recipe stamps.
- **The recipe is TECHO5's, and those sites ran.** Seven of the nine patched
  sites of the `access` table follow TECHO5's install-churro recipe; the
  loader built from exactly those seven was the one uploaded read-only on
  2026-12-24 (image SHA-256
  `0517275340c14945e03da28e61d82801298badd773daaf9e5cbc15a2b35abd1a`). The
  other two are firebreak's own: the flash-lock bypasses the flash stages need
  on a locked device, derived from the same U-Boot disassembly; the full run
  on 2026-12-25 used the nine-site image and flashed without meeting "command
  restricted". The table's patched payload hashes to
  `c1d8fac770623de16e6806095b496ff76813b130036d88df02897b9ff9b65c5a`, and
  its signed loader image verifies under the key-fit of Churro's own
  `brhgptlk`.
- **The slot loaders are Ganache's, re-derived site by site, and ran on that
  unit.** The injected code, the redirected call and the product hook were
  re-encoded for Churro's U-Boot and checked by disassembly against the
  Ganache tables that ran on a unit on 2026-12-22; every preimage was verified
  byte for byte before the patch was written. `select-a`, `recovery-b` and
  `root-a` started and completed their stages, and the fastboot product names
  `churro-bcb-1` and `churro-rec-11` were accepted.
- **`root-a` is two patches on stock.** It disables the SELinux enforcement
  call and the verified-boot command line, both read from Churro's own U-Boot;
  the patched payload hashes to
  `ec81be7e1b04c7a35e1409b9b422420db60b855ef715f0cf0cdd1d310a7ba8c6`. It
  carries no button hook — see below.
- **The recovery configuration on the unit was `churro-pvt-recovery`.** It
  booted on that 8349 unit; the `recovery_product="cannoli"` wrapper was
  needed because the stand-in TWRP reports `ro.product.device=cannoli`.

## What has not been checked

These are the open questions left after the one run on 2026-12-25:

- **No button hook.** Ganache's `root-a` lets a held volume-up make stock
  U-Boot answer its boot mode 8; Churro's volume-up key sits behind a CPLD on
  I²C, not on a GPIO stock U-Boot reads, so its `root-a` carries no hook, and
  getting back into TWRP after rooting is an open question: the route that ran
  restarted through the loader. The download window and a RAM loader remain
  the way in.
- **The recovery on another unit.** Cannoli's TWRP is a stand-in; it booted on
  the 8349 unit that ran the route, but has not run on another build or board
  revision. Churro's U-Boot sets `bootimage_size` to 0xc1c000 (12697600
  bytes), less than the boot volume, so the packer leaves out the TWRP
  ramdisk's optional tools (Python stdlib, bash, nano and its terminfo) named
  by `ramdisk_drop` to keep the image under that read limit.
- **The recovery configuration on other board revisions.** The route is set to
  `churro-pvt-recovery`, read from the 8349 OTA's `boot.img` FIT and booted on
  the unit that ran the route. Another unit's board revision may carry
  another; read its FIT and set the route to the configuration its stock tree
  boots before flashing.
- **`stock` and the other builds.** `stock` has put no build back on a Churro
  yet, and the unlock has run on 8349 only; the other five builds have not run.
- **The eFuse and the volume limits.** The eFuse values were not read, so the
  anti-rollback check trusts the FIT's declarations (version 2, in the U-Boot
  all six builds ship), and the slot-B sizes the route trusts — 13676544 for
  `boot_b`, 1032192 for `uboot_b` — are read from Churro's U-Boot volume
  table; the access loader also reports them through `partition-size:*`.

## The route

The shape Ganache's ran, through the bootloader's USB loader over the debug
pads:

1. the `access` loader starts in RAM and reports what the Echo is;
2. `select-a` keeps slot A selected;
3. the TWRP is written to slot B;
4. `recovery-b` selects slot B and asks stock U-Boot for its recovery;
5. the Echo restarts into TWRP, backs up slot A, slot B and the boot metadata;
6. the rooted system image is built on the computer and written to slot A,
   with slot A's stock boot image and the rooted bootloader (`root-a`, which
   carries no button hook);
7. `select-a` selects slot A and the Echo restarts into rooted Fire OS.

`stock` puts Amazon's build back on both slots and takes TWRP out, keeping
userdata, as Ganache's does.

**Getting back into TWRP after rooting is an open question**: with no button
hook, a Churro in rooted Fire OS has no held-button way back to slot B's
recovery; the download window and a RAM loader remain the way in. The route
that ran on 2026-12-25 restarted through the loader, so the hook has not been
tried.

## The pads

The Echo Pop has no USB port. Its bootloader's loader is reached over the
seven pads of the small power/debug board at its back, under the rubber ring:
D+ is pad 2 (the green wire), D− is pad 3 (the white wire), and ground is
pin 5; pads 1, 4, 6 and 7 are to be left alone. No 12 V has been reported on
these pads — unlike Ganache's — but check with a meter before connecting
anything, and feed the Echo from its own adapter, not over the pads.

At power-on the bootloader shows itself as 0e8d:2000 for about a second, with
no button held: that is the window firebreak uploads the loader through.
Holding volume-down at power-on instead makes stock U-Boot's own fastboot
answer as 1949:0690, but the route does not use it.

## Before you flash

- [ ] Read [the Ganache guide](ganache.md), especially what the route does at
      each stage, and [The pads](#the-pads) above: check D+, D− and ground
      with a meter before connecting anything.
- [ ] Confirm the unit's board revision and read its `boot.img` FIT, so the
      `recovery_config` is set to the configuration that unit's stock tree
      boots.
- [ ] Back the Echo up. The route writes slot A's system, boot and bootloader;
      `unlock` keeps userdata, but a wrong recovery configuration or an
      incompatible stand-in TWRP can leave the Echo without a working
      recovery.
- [ ] Accept that the route has run on one Churro (8349, 2026-12-25) and not
      on another build or board revision: the backup it takes is the way back.
- [ ] Have the serial to hand (`--serial`), as the loader stage watches for
      the download window.

[What has run on an Echo](ganache.md#what-has-been-verified) in the Ganache
guide is the reference for what the same shape of route does when it works.
For Churro, the route ran end to end on one unit on 2026-12-25 (Fire OS
6.5.7.5/8349, slot A); `stock` and the other five builds have not run. This
page will be updated as units confirm each stage.
