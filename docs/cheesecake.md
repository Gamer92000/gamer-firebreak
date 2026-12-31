# Root an Echo Dot with Clock (5th Generation)

Use this guide for **Cheesecake, model `AEOCZ`**, on any of the six builds
firebreak lists: **8888, Fire OS 6575.1**, which it roots when no build is
named, and 6562, 8149, 8338, 8344 and 8349, each rooted as it stands, since
all six ship one firmware. firebreak puts rooted stock Fire OS in slot A and
headless TWRP in slot B, and keeps userdata. There is nothing to build:
firebreak downloads the few pieces it needs, each pinned by hash, and makes
the loaders and the rooted system image itself, on this computer. Run it from
a checkout of this repository, as `uv run firebreak`: the firebreak on PyPI
has no Cheesecake.

> [!IMPORTANT]
> **This route has run on four Cheesecakes**: `unlock` from end to end on
> one on 2026-12-16, on 8349, with the recovery of 2026-12-14, and on three
> since, on 8888, two of them after [the upgrade](#a-unit-on-older-firmware).
> The recovery pinned since, that of 2026-12-20, is named by no report: it
> fills the light ring, as Cannoli's does, where it ran. `stock` has run on
> one, with 8888 and before it wrote firmware, and so, by one report, has
> firebreak's read of the bootloader's four partitions, on the launch
> firmware; no other build has run. The route is Cannoli's, over Cheesecake's
> own images; what was assumed rather than read, and what those runs showed
> of each, is listed under [What has run on a
> Cheesecake](#what-has-run-on-a-cheesecake). Keep the soldered connection on:
> it is the way back in, and a run that stops is finished by running the
> command again.
>
> Community supported. This Echo's route is kept by its author, Gamer92000,
> not by firebreak's maintainer, who has not tested it. It needs a soldered
> USB connection. Its rooted Fire OS takes adb from this computer's key alone,
> unless `--insecure-adb` opens it to any computer; its TWRP takes adb from
> any computer.

Cheesecake is the Echo Dot (5th Generation) with a clock display behind its
front panel: the same MT8519 SoC, the same NAND UBI volumes and the same
kinds of firmware, each an image of its own. It has no published amonet
unlock either, so it takes a route of its own, `unlock --device cheesecake`,
declared as a device plugin like the others. It is Cannoli's route whole:
[the Cannoli guide](cannoli.md) has it in full, this one says where
Cheesecake differs, and [the implementation notes](unlocking.md#cheesecake)
explain the boot chain and credit the research and software used.

## Connect USB

> [!WARNING]
> Where the USB pads are was **assumed** to be where the Echo Dot (5th
> Generation) has them, and on the first Cheesecake opened, on 2026-12-16,
> they were: the whole unlock went over these three. Three more Cheesecakes
> have run the route since, over pads their reports do not place. Find the
> pads, and make sure which is ground, D− and D+ before USB is connected to
> them. A pad that carries another voltage can damage the Echo or the
> computer.

On the Echo Dot (5th Generation) USB is exposed on the 3×3 matrix of gold
test pads in a recess behind the base's rubber foot: the matrix sits in a
white silkscreen box between the two large gold screw holes. Held as the
board is printed, `FLEX SIDE` at the top, GND is the centre pad of the nine,
D− the pad straight below GND, and D+ the corner pad to the left of D−.
[This visualization][visualization] shows the pads on a Dot, and [Echo Dot
Assist's guide][eda-pads] draws that board as printed. The first Cheesecake
opened has the matrix there, its pads where a Dot's are.

1. Disconnect power and USB.
2. Find the pads, and check the three against the USB connector's own ground
   and data lines with a meter before soldering to them.
3. Solder D+, D−, and ground to a USB cable or breakout. Leave the cable's
   5 V wire disconnected from these pads.
4. Insulate the connections and connect USB to the host. The Echo is powered
   from its own adapter; firebreak asks for that power to be cut and
   connected again each time it needs the Echo's bootloader.

The same three wires are the way back in if rooted Fire OS ever fails to
start: firebreak starts the Echo in its bootloader and puts TWRP back.

[visualization]: https://www.briandorey.com/post/echo-dot-5th-gen-smart-speaker-teardown#gallery-7
[eda-pads]: https://github.com/Gamer92000/echo-dot-assist/blob/main/devices/cannoli/README.md#1-open-the-dot-and-wire-usb

## Prepare the host

With the [prerequisites](../README.md#install) installed, one rule lets
firebreak reach the Echo's bootloader over USB. On Linux, from a checkout:

```sh
sudo groupadd -f plugdev
sudo install -m 644 contrib/73-cheesecake.rules \
  /etc/udev/rules.d/73-cheesecake.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
sudo usermod -aG plugdev,dialout "$USER"
```

Log out and back in if your account was added to either group. A user at
the machine needs neither: `TAG+="uaccess"` in `contrib/73-cheesecake.rules`
covers a local desktop session, and the groups matter over SSH or on a host
without systemd's `uaccess`. The rule is Cannoli's line for line, but for
the two ids that are this Echo's, each read from its own images: U-Boot's
fastboot, `1949:0670`, in the U-Boot payload, and the adb of rooted Fire OS,
`1949:0678`, which the system's `init.project.rc` sets, naming Cannoli's as
`0x066x` and Cheesecake's as `0x067x`. The bootloader is MediaTek's
`0e8d:2000`, as every Echo's here is.

On a Mac none of this is needed: on 2026-12-16 the unlock ran from start to
end on one, with no rule and no driver, and its bootloader came up as a
`/dev/cu.usbmodem` port for about half a second after power-on.

On Windows, running `uv run firebreak` natively rather than in WSL is
reported to be what catches the bootloader's short USB window on a Cannoli:
pyserial sees it as a COM port at once, where a USB bridge in WSL does not
attach in time. Fastboot there needs Amazon's vendor ID in
`%USERPROFILE%\.android\adb_usb.ini` (`0x1949`) and Android's bootloader
driver.

TWRP does not come up as an Amazon or a MediaTek device: it is Google's
`18d1:d001`, named `Cheesecake-TWRP`, and came up so on the first Cheesecake
that ran the unlock. [If TWRP does not answer](#if-twrp-does-not-answer) says
what firebreak reports in each case. Keep the Echo off Wi-Fi until it is
rooted, so an update cannot replace the supported firmware.

## What firebreak downloads

Every piece is fetched from a fixed URL and checked against its SHA-256 and
size before anything is written. None of it is Amazon's except the OTA.

| Piece | Where from | What it is |
| --- | --- | --- |
| The 8888 OTA | Amazon's own server, as for every device | the stock system, boot, U-Boot, TEE, SCP, MCUPM and bootloader images; downloaded whatever build `stock` puts back, since TWRP and the loaders are made from it |
| Another build's OTA, where `stock` is given the build | the same | that build's own stock images |
| `twrp-cheesecake-<version>-<date>.zip` | [the recovery's release][recovery] | the TWRP ramdisk and its headless graphics library; firebreak packs the recovery image around Amazon's stock kernel |
| `cheesecake-adbd-<hash>.zip` | [the recovery tree's release][recovery] | the daemon that gives rooted Fire OS its root adb shell; built from AOSP |
| `ubivol.img` | the same release | the helper recovery uses to write and read back UBI volumes |
| `cheesecake-tools-<hash>.zip` | the same release | `magiskpolicy`, which patches the SELinux policy in recovery's memory: the one program of this route the Echo runs there |

All four come from Cheesecake's own release and none from Cannoli's or
Brownie's. The daemon, the policy tool and the UBI helper hold Cannoli's
programs byte for byte, in archives that name Cheesecake; the recovery is
built from Cannoli's tree over Cheesecake's own stock boot image. The
release's recovery is named by no Cheesecake report, and the one before it,
of 2026-12-14, is named by two: the one that first ran the unlock and one
that ran the upgrade. The pieces live in firebreak's cache, so a second run
downloads nothing. [The recovery tree][twrp-builder] builds the four archives
from pinned sources; a maintainer publishes them, and nobody who roots an
Echo needs that repository.

[recovery]: https://github.com/Gamer92000/twrp_device_amazon_cheesecake/releases
[twrp-builder]: https://github.com/Gamer92000/twrp_device_amazon_cheesecake

## Check the connection first

```sh
uv run firebreak unlock --device cheesecake --check
```

This does all that `unlock` does before its first write, and nothing more. It
reads the access loader out of the OTA, asks for the Echo's power to be cut,
listens, and sends the loader into the bootloader's RAM. Then it asks the
loader what it is and how large slot B's partitions are, which is what an
unlock asks before it writes, and sends it `reboot`, which should start the
Echo again. Nothing is written, to either slot. Where the loader does not
leave USB, the run says so: disconnect and reconnect the Echo's power, which
starts it as before. `--check` has run on no Cheesecake, and what is read of
its last step is in [unlocking.md](unlocking.md).

## Unlock and root

```sh
uv run firebreak unlock --device cheesecake
```

Nothing needs to be plugged in yet. firebreak downloads what it needs, asks
before the first write, `install TWRP in slot B, then replace slot A with
rooted Fire OS`, and asks about a rooted build too, but only one that no
Cheesecake has been restored to and unlocked from: 8888 has been both, on one,
by the report of 2026-12-17, and is marked verified; 8349 has been unlocked from
on one, and is still asked about. Each time it needs the Echo's bootloader it
asks for the Echo's power to be cut, starts listening on USB, and the power is
connected again. The bootloader answers on USB for under a second after
power-on, so it only works in that order.

Then, by itself:

1. Slot B gets TWRP and the bootloader that starts it, and the Echo restarts
   into it.
2. Slot A, slot B and the boot metadata are backed up to this computer, in
   `<data>/firebreak-backups/cheesecake-<serial>`, where `<data>` is
   `~/.local/share` on Linux and macOS. A later run of the same Echo reuses
   it.
3. firebreak reads the stock system image out of the OTA, on this computer,
   keeping every owner, mode and SELinux label, and rewrites the files that
   root it. The one file it does not make itself is the SELinux policy:
   recovery patches that with `magiskpolicy`, in its own memory, and hands
   it back. Then firebreak writes the image again, reads it back and
   compares it, pushes it to recovery, and has the Echo's own kernel mount
   it and read the changed files back. Nothing of this needs room on the
   Echo: a few seconds on the computer.
4. Slot A gets that image, the stock boot image and the rooted bootloader,
   each read back and compared, and the bootloader selects slot A. Then
   firebreak waits for the new system's adb, for up to 10 minutes: a first
   boot after a new image is slow.

> [!NOTE]
> A running TWRP has no screen, and says it is up on the Echo's light ring,
> which fills in TWRP's orange once its adb is ready: the recovery's own
> script takes the ring over from the kernel's boot animation. No
> Cheesecake report names that script as having run. Should the ring keep
> turning instead, that is the kernel's own boot animation, and no sign that
> TWRP failed or of a boot loop. Nothing drives the clock display: what it
> shows is the kernel's own doing. TWRP is on USB as `18d1:d001`,
> `Cheesecake-TWRP`, and nothing is written while firebreak waits for it.

Before anything is flashed, the Echo's own loader tells firebreak how large
slot B's two volumes are, and the run stops where they are not what Cannoli's
Echoes report. Every write is read back and compared, and slot B is checked
unchanged before slot A is ever selected. `--force` skips the questions.
firebreak works on one Echo at a time, and stops where adb or fastboot sees
more than one: unplug the others.

Once the install has finished, the bootloader in slot A boots slot B's
recovery while Volume Up is held from before the power goes on, as on a
Cannoli. Until then the button does nothing. The hook that reads it is
Cannoli's, and it read the same on the first Cheesecake that tried it, on
2026-12-16. No report since says whether it was tried as firebreak leaves
it: the one of 2026-12-20 held Volume Up at power-on only after another
port had changed what the button starts, and Fire OS came up.

Rooted Fire OS has a root adb shell over USB that takes this computer's adb
key alone: the image carries it as `/adb_keys`, so firebreak reads
`~/.android/adbkey` before anything is written, and starts adb once to make
one where there is none. `unlock --device cheesecake --insecure-adb` leaves
the root shell open to any computer, with no key. Either way its network
listener stays off. TWRP takes adb from any computer. If the first boot's adb
refuses this computer, the run stops and says to run the command again with
`--insecure-adb`. SELinux stays enforcing, with only the root `su` domain
permissive. The system starts no updater service and blocks Amazon's update
hosts.

## A port on top: layers

As on a Cannoli, a port for the Echo can go on in the same run, as a
**layer**:

```sh
uv run firebreak unlock --device cheesecake --overlay <the port's layer>.zip
```

[The Cannoli guide](cannoli.md#a-port-on-top-layers) has what a layer is and
how it is checked. For a Cheesecake two things differ:

- A layer may name any of the six builds, since every build is rooted where
  it stands: `unlock` puts that build on the Echo before it bakes the layer
  in, whatever the Echo held.
- A layer's manifest names a Fire OS build, not an Echo. One made for
  Cannoli on 8888 or 8349 names a build Cheesecake has too, and firebreak
  takes it; nothing in a layer says which Echo's bundle it was made from.
  So take one made for Cheesecake, from its own update bundle.

## Which build gets rooted

Echoes ship on, and Amazon updates them to, **8888**. `unlock --device
cheesecake` roots an Echo on 8888 on 8888, and one on any other listed build
on that build. In TWRP, firebreak tells which build slot A holds by hashing
its boot image against the builds the survey read. Then:

- **Any of the six**: rooted on that build, from an image made of that
  build's own OTA, and that build's stock boot image goes back on. Rooted
  8349 has run on one Cheesecake, on 2026-12-16, and rooted 8888 on three
  since; the other four have run on none. 8888 is marked verified, as
  [Restore stock](#restore-stock) has put it back on one, so it alone is not
  asked about first; each other is, and `--force` answers for it.
- **A boot image left half-written**, as a run that stopped while it wrote
  `boot_a` leaves it, or an empty `boot_a`: rooted 8888 is written over it,
  or the build a layer or `--to` names, and firebreak says so. 8888 is the
  newest build firebreak lists, so only a layer's or `--to`'s older build is
  asked about there. On an Echo whose firmware is 8888's already, that
  needs the backup the stopped unlock made on this computer; without it
  firebreak stops with nothing written, and
  [Restore stock](#restore-stock) puts a stock build back. On older
  firmware the upgrade comes first and writes a whole stock boot image
  over it, so no backup is needed.
- **Any other build**: firebreak stops, and nothing is written to slot A.
  TWRP is in slot B; [Restore stock](#restore-stock) puts a stock build
  back.
- **Firmware no listed build ships**, as the 2022 launch firmware:
  [brought up to 8888 first](#a-unit-on-older-firmware), whatever build
  slot A holds, and then rooted on 8888.

TWRP, and the loaders that run in the Echo's RAM, are made from the 8888 OTA
whatever the Echo holds: firebreak's patches were made for the U-Boot all six
ship. An Echo that is already rooted on 8888 stays there, since `unlock`
keeps the build it runs; one rooted on an older listed build is asked whether
8888 goes on in its place. To move one to 8888, run `unlock --device
cheesecake --to 8888`: on another listed build, a rooted one among them,
firebreak puts rooted 8888 on it in its place, as it does a layer's build,
and keeps its setup and the rest of `/data`. On 8888 already, it says the
Echo is rooted and writes nothing. Where a layer names another build,
firebreak stops before the Echo is touched. A layer or `--to` on an Echo
rooted on a build firebreak does not list is refused as well, since in
TWRP firebreak could not tell what slot A holds. A build not yet verified
on the Echo is asked about before slot A is written, and so is an older
one going on over a newer one's `/data`. Or put stock 8888 back on both
slots first with [Restore stock](#restore-stock), then unlock again.
`--to` has run on no Cheesecake.

`unlock` on an Echo in rooted Fire OS roots it again, through the loader and
TWRP, where layers are given, `--to` names another build than the Echo
runs, the Echo runs a listed build older than 8888, or its adb is not what
the run asks for: locked where the run was given `--insecure-adb`, or open
where it was not. Otherwise the run says the Echo is rooted and writes
nothing.

## The eFuse

An Echo's bootloader keeps a version in its eFuse for each kind of firmware
it starts: the TEE, the U-Boot, the SCP and the MCUPM. Before it starts an
image it reads the version the image declares. One that declares less than
the eFuse's is refused and never starts; one that declares more is burned
into the eFuse first.

Every one of the six builds declares the same versions, TEE 2, U-Boot 2, SCP
0 and MCUPM 0, with 1 for the bootloader, read from each OTA with
firebreak's own readers on 2026-12-14; [the devices doc](devices.md#cheesecake)
has it in full. So no listed build is refused after another has run. The two
U-Boot images the route writes declare what stock's does. Before the
upgrade, `stock` or the unlock writes anything, firebreak reads in TWRP the
version each of the Echo's volumes declares, of every kind, and the version
its bootloader declares in each of its four `brhgptlk` partitions, and stops
where the build's declares less:

> Fire OS 8888's U-Boot declares anti-rollback version 2, below the 3 this
> Echo's firmware already runs, so its eFuse would refuse it. This run did
> not write slot A

The bootloader's own version is burned upward only, so nothing is written
over a bootloader that declares more than the build's either. The check is
there for firmware firebreak has not read, should a TEE, a U-Boot or a
bootloader declare more: running it raises the eFuse, and the bootloader
would then refuse every listed build.

The bootloader itself is written as on a Cannoli. `stock` and the unlock
write the build's image to the four raw partitions where the Echo's differ
from it, asked on their own, and say the write may be one-way where the
Echo's bootloader declares a lower version than the build's, or nothing
firebreak can read:

> write the 8888 bootloader, four volumes

A launch Cannoli's bootloader does not start the 8349 SCP, which leaves its
light ring dark until the bootloader is written, and that is why Cannoli's
route writes it. Whether a Cheesecake's 2022 bootloader starts 8888's SCP
is not read: the route treats it as Cannoli's and writes it too, and the
question claims only the write. The report of 2026-12-17 had read the four
by hand on one Cheesecake, on the launch firmware; that of 2026-12-28 is the
first to say firebreak read them, on the same unit, and wrote them where
they differed. Where recovery cannot find the partitions, a run stops at the
first read, before anything is written.

## A unit on older firmware

An Echo on any of the six builds is rooted or restored where it stands, as
[above](#which-build-gets-rooted): all six ship one firmware, so no run of
`unlock` or `stock` writes to its TEE, SCP or MCU firmware, and it is never
brought to another build's. Older firmware here means firmware no listed
build ships, the 2022 launch firmware being the one known.

The LED manager is in the SCP the six builds ship. A unit that left the
factory on the 2022 launch firmware, `NS6555/4302N`, holds an SCP without
it, and `stock` and `unlock` as they were left it there, so its light ring
stayed dark. Jonas Wolf reported one on 2026-12-17
([#12](https://github.com/Gamer92000/gamer-firebreak/issues/12)), after
`stock` had put 8888 on both slots and `unlock` had rooted it. Run again
with the upgrade on 2026-12-28, it came right: the boot log's three
`aceLedMgr_init: -2` were gone, and the ring lights on mute and answers
Home Assistant.

Where one of `mcupm_a`, `scp_a`, `tee1` or `tee2` is not 8888's, TWRP on the
Echo is the state `stale-twrp`, and `unlock` and `stock` both bring it up
before anything else, as Cannoli's route does a Dot on firmware before
8349. From TWRP, after one question, firebreak writes stock 8888's system,
boot image and U-Boot to slot A, then `mcupm_a`, `mcupm_b`, `scp_a`,
`scp_b`, `tee1` and `tee2`, nine volumes, each read back, and then the
bootloader's four raw partitions, where the Echo's differ from 8888's, with
nothing more asked of the upgrade itself, as a Cannoli's upgrade does. A
`--to` or layer build older than the Echo's is asked about before the
upgrade writes, as [above](#which-build-gets-rooted) says, since it puts
stock 8888 in slot A over the build the Echo's `/data` ran. The run goes on
in the same recovery: for `unlock`, the backup, the rooted image and slot
A; for `stock`, both slots.

Before the question, firebreak reads in TWRP the version each of the Echo's
volumes of every kind declares, and its bootloader's, and stops with nothing
written where 8888's image of a kind declares less, as
[the eFuse](#the-efuse) says. Then it asks:

> upgrade nine Cheesecake volumes to stock 8888, which may be one-way: the
> first 8888 TEE boot burns the anti-rollback eFuse where this Echo's TEE
> declares a lower anti-rollback version

No report gives the launch firmware's hashes or what its volumes declare,
so its volumes are not named, as Cannoli's launch firmware is by one factory
unit's reading, and whether its bootloader starts 8888's TEE and SCP is not
read: the bootloader is written rather than left, as [the eFuse](#the-efuse)
says. This has run on two Cheesecakes since, on 2026-12-20 and 2026-12-28:
the volumes were written and 8888 rooted on both, the question is said to
have been asked on the second, and neither report says what its volumes had
declared. Treat a first run of it as a test, on a unit whose data is nothing
to you: the eFuse, once burned, does not come back.

## If a run stops

Run the same command again, with the same layer if you gave one. firebreak
looks at what the Echo is doing and carries on from there: a bootloader left
in the Echo's RAM is used, an existing backup is kept, and a volume that
already holds its image is not written twice. If rooted Fire OS does not
start and nothing shows on USB, run the command again too: it starts the
Echo in its bootloader and puts TWRP back.

### If TWRP does not answer

After the Echo restarts into slot B, firebreak waits up to three minutes for
TWRP's adb. When it gives up, it says which case this computer sees:

- **The Echo is on USB as `18d1:d001`, and adb does not see it.** TWRP is
  running, and firebreak says so during the wait as well. On Linux, where
  this user cannot open the Echo over USB, adb leaves it out of `adb devices`
  altogether rather than naming it: the wait says so and prints the commands
  that let it, the udev rules and the group in
  [the README](../README.md#linux), and goes on by itself once adb sees the
  Echo. On Windows, adb
  has no driver it can use: give the Echo the driver you gave the fastboot,
  as [the Cannoli guide](cannoli.md#if-twrp-does-not-answer) says. TWRP takes
  adb from any computer, so another computer finishes the install too.
  Leave the Echo as it is and run the same command again: it carries on
  from TWRP.
- **The Echo is on USB as `18d1:d001`, and adb answers, but not as the TWRP
  firebreak wrote.** The message says what adb answered.
- **The Echo is on USB as something else, `1949:0670` for one.** That is
  this Echo's fastboot: the recovery did not start. On a Brownie the
  bootloader does not run what this route writes to `uboot_b` and starts
  stock from slot B instead; on the first Cheesecake it did run it.
- **Nothing from the Echo is on USB.** The recovery did not start, or it
  started without its USB: check the soldered wires and try another USB
  port.

In the last three cases nothing has been written to slot A. Keep slot B
selected and run the command again, which restarts into TWRP. If it fails
the same way, [the troubleshooting guide](troubleshooting.md#an-echo-dot-5th-or-4th-generation-whose-twrp-does-not-answer)
has more: how to tell which bootloader answered, and the way back to stock
Fire OS. On a Cheesecake that has not run either.

### What `fastboot getvar product` answers

It names the program the Echo is running, not its board:

| Answer | What is running |
| --- | --- |
| `cheesecake` | firebreak's `access` loader, started in the Echo's RAM; and the Echo's own bootloader, which answers the same from its fastboot mode, as a stock Cheesecake did on 2026-12-16 |
| `cheesecake-bcb-1` | firebreak's slot loader, started in the RAM, once its write of the selected slot has succeeded: the BCB is the bootloader control block |
| `cheesecake-lgoprb-v4-?` | the slot B loader firebreak wrote, which starts the recovery |
| `cheesecake-keys-…` | the rooted slot A bootloader firebreak wrote |

The stock bootloader carries `cheesecake` as its only name, so `product`
alone does not tell it from the `access` loader. Its fastboot is what a
stock Echo comes up in when the action button is held from before power-on.

Do not use TWRP's generic wipe, format, or ZIP installation on this Echo.
Those operations have not been validated for Cheesecake's NAND layout.

## Restore stock

```sh
uv run firebreak stock --device cheesecake
```

This puts the stock 8888 bootloader where the Echo's differs, and its
system, boot image and U-Boot back on both slots from the OTA, read back and
compared, with its TEE, SCP and MCUPM where the Echo's differ, and selects
slot A. The bootloader and the firmware are each asked about first, and only
where the Echo's differ. It works from TWRP, from rooted Fire OS and from an
Echo that shows nothing on USB. TWRP and the rooted bootloaders go with it:
afterwards the Echo is Amazon's own on both slots, and the only way back in
is the bootloader's USB loader. `stock` has run on a Cannoli, and on one
Cheesecake with 8888, on 2026-12-17's report, before `stock` wrote any
firmware. Userdata is not touched, so a port that went on as a layer loses
its files in the system image and keeps its data under `/data`. The backup
is not needed for it.

To put another listed build back instead, name it:

```sh
uv run firebreak stock --device cheesecake 8349
```

`firebreak builds` lists the six, newest first: 8888, 8349, 8344, 8338, 8149 and
6562. Each is put back from its own OTA, with its own system and boot image. All
six ship one bootloader and one firmware, so with one of them `stock` writes
what it writes with no build, under another system and boot image. All six
declare the same anti-rollback versions, so [the eFuse](#the-efuse) refuses none
of them after another has run, and firebreak reads the Echo's own versions
before it writes to be sure of it. With 8888 the build is not asked about, as
one Cheesecake has been restored to it and unlocked from it, though before
`stock` wrote any firmware; with each other build it is asked about first, as
none has been put back on a Cheesecake. TWRP, and the loaders that run in the
Echo's RAM, are made from the 8888 OTA whatever the build. The U-Boot `stock`
writes is the build's own, unpatched.

## What has run on a Cheesecake

**`unlock`, once, on one Cheesecake, on 2026-12-16**, from a Mac on Apple
Silicon with platform-tools 37.0.0. The Echo was on 8349, Fire OS 6.5.7.5,
so firebreak rooted it where it stood, as
[Which build gets rooted](#which-build-gets-rooted) says: it downloaded the
8349 OTA as well as the 8888 one, asked about rooted 8349, and made the
image from that build. From the command to rooted Fire OS took under six
minutes, both downloads included. Nothing was written twice and no run
stopped:

1. Three times, at a power-on the run asks for, the bootloader took
   firebreak's loaders over its USB loader; the first reported slot B's
   volumes at Cannoli's sizes.
2. TWRP and the loader that starts it went to slot B, and the Echo came up
   in TWRP 25 s after its restart, on USB as `18d1:d001`.
3. The system, the boot image and the U-Boot of both slots, and misc, were
   backed up to the computer, each read back and verified.
4. The policy tool patched the SELinux policy in recovery's memory; the
   rooted image was built on the computer, 121262080 bytes, and written to
   slot A and read back, as the stock boot image and the rooted bootloader
   were after it.
5. Rooted Fire OS answered adb 33 s after its restart: `uid=0(root)` in
   `u:r:su:s0`, with `ro.adb.secure` 1, from this computer's key alone.

So each of the four files of the release of 2026-12-14 ran on a Cheesecake:
the recovery, the adb daemon, the policy tool and the UBI helper. The
release firebreak pins is `recovery-2026-12-20`: its recovery carries the
light ring's script, as Cannoli's does, and is named by no Cheesecake
report; the same script filled a Cannoli's ring on 2026-12-21. Its other
three files are those of 2026-12-14, byte for byte.

**What that showed of what had been assumed from Cannoli:**

- **The USB pads** are where a Cannoli's are, on that unit, and the whole
  run went over them.
- **Slot B's sizes** are Cannoli's: the loader reported `boot_b` 13676544
  bytes and `uboot_b` 1032192.
- **The bootloader runs the recovery loader** written to `uboot_b`, as a
  Cannoli's does.
- **The board boots its PVT recovery configuration**,
  `cheesecake-pvt-recovery`, the one the recovery image starts; an Echo of
  another revision would want its own.
- **The button hook** works: it reads Volume Up over the fourth I2C bus at
  address `0xf0`, on pins `SDA4` and `SCL4`, where Cannoli's does. Once the
  install was through, the button held from before power-on started slot
  B's TWRP, where adb saw `omni_cheesecake` on `18d1:d001`.
- **The clock display showed nothing in TWRP**, by the tester's account, and
  in rooted Fire OS shows the time as stock does. The tester read the
  display as three Awinic AW21036 drivers and the ring as a TI LP5036;
  nothing in this recovery drives either.

Before the unlock, the tester brought the stock Echo into its bootloader's
fastboot with the action button, and `report` read there: `product`
`cheesecake`, `unlock_status` `false`, and anti-rollback TEE 2 and
bootloader 1, which is what every OTA declares.

**On a second Cheesecake, reported on 2026-12-17 by Jonas Wolf**, from
Windows: a C4E8S3 on its launch build, `NS6555/4302N`, built 2022-11-03.
Three runs, as they were reported:

- `unlock` stopped, as the build is none of the six listed. Nothing was
  written to slot A.
- `stock --device cheesecake` put 8888 on both slots, and no firmware, as
  `stock` wrote none then. It boots.
- `unlock --device cheesecake --overlay …` rooted it: Fire OS 6575.1
  (NS65751/8888), root adb. TWRP came up on USB and answered adb once
  `bind.sh` and `usb.rc` carried the change of
  [#4](https://github.com/Gamer92000/gamer-firebreak/pull/4) and LF line
  endings, where Git for Windows had checked them out with CRLF. The light
  ring stayed dark. Read from the rooted unit: `scp_a` is of 26 July 2022
  and has no `Ledmgr` string, and `brhgptlk_0` to `brhgptlk_3`, `mcupm_a`
  and `tee1` are not 8888's.

**On a third, reported on 2026-12-20 by taqee**, from Windows 11 with
platform-tools 37.0.4 and gamer-firebreak 1.11.1: an AEOCZ that came on
8888, Fire OS 6575.1, so it was rooted where it stood. The first `unlock`
caught the preloader, `0e8d:2000`, and stopped at `Cheesecake fastboot
failed; no further writes attempted`: Windows had the loader, `1949:0670`,
with no driver fastboot could use. With a compatible Android bootloader
driver given it by hand and `0x1949` in `adb_usb.ini`, the same command ran
from end to end. It wrote TWRP to slot B, which answered adb, was asked
about rooted 8888, made and verified the backups, wrote a rooted image of
121106432 bytes to slot A with the stock boot image and the rooted bootloader,
read back, selected slot A and restarted into rooted Fire OS, which answered
`uid=0(root)` to the tester's key. The clock display and the buttons worked
after. By the tester's read, slot A's stock boot image hashed `10c7ecc4…`,
8888's as the survey has it.

**On a fourth, run on 2026-12-20 and reported on 2026-12-21 by ezfrag2021**,
from an Apple Silicon Mac with platform-tools 37.0.3 and firebreak 1.11.1, on
the recovery of 2026-12-14: a unit on older firmware whose build is not known,
read in its fastboot report as TEE anti-rollback version 2 and bootloader
version 1. The nine-volume upgrade ran, all nine writes completing, and the Echo
was rooted on NS65751/8888, its adb answering `uid=0(root)`.

**The second again, on 2026-12-28**: `unlock --device cheesecake --overlay
…` found the nine volumes and the four `brhgptlk` partitions still on the
2022 firmware, asked before the one-way TEE and eFuse step, brought all of
them to 8888's and rooted it as before. Before, every boot logged
`aceLedMgr_init: -2` from `libhmled.so`, three times, and fell back to the
port's own controller; after, the boot log has no such line, and the ring
lights on mute and answers Home Assistant.

**Not yet run on a Cheesecake:**

- the recovery of 2026-12-20, whose ring's script filled a Cannoli's ring on
  2026-12-21: no report since names its recovery, and one names the one
  before;
- `stock` with any build but 8888, and `stock` writing a bootloader, a TEE,
  an SCP or an MCU firmware: the one `stock` ran before it wrote any;
- `--check`, which has run on no Cheesecake;
- the read of the bootloader's four raw partitions on a unit on a listed
  build: one report says it ran, on the launch firmware, and the two of
  2026-12-20 and 2026-12-21 name no commit that would tell;
- what the launch firmware's volumes declare: neither run of
  [the upgrade](#a-unit-on-older-firmware) says;
- rooted 6562, 8149, 8338 or 8344;
- a layer putting its build on an Echo that runs another;
- the command again on a rooted Cheesecake begun in rooted Fire OS: it ran
  once, on 2026-12-28, and the report does not say where the Echo was when
  it began;
- `--insecure-adb`;
- the route from Linux, so the udev rule's two ids have gone through no
  rule: a Mac needs none, and Windows has run it twice;
- a Cheesecake of another board revision: the three since the first do not
  say which theirs are.

Read on a computer, on 2026-12-14 and on 2026-12-18, with firebreak's own
readers:

- **The six OTAs**, each whole: every image matches its manifest and the
  partition table, and all six ship one bootloader, U-Boot, TEE, SCP and
  MCU firmware.
- **The anti-rollback versions** all six declare: TEE 2, U-Boot 2, SCP 0,
  MCUPM 0, and 1 for the bootloader.
- **The four firmware images of the 8888 OTA**, `scp`, `mcupm`, `tee1` and
  `tee2`, read from its payload with firebreak's own reader on 2026-12-18:
  each is the survey's row and the same in all six builds, and 8888's SCP
  carries the LED manager.
- **The four `brhgptlk` images of the 8888 OTA**, read the same day: one
  image of 245760 bytes under four names, the survey's row and the same in
  all six builds. It opens `NANDCFG!` as Cannoli's does, and declares
  version 1.
- **Cheesecake's U-Boot against Cannoli's.** Over the first 640 KiB of each
  payload, 154036 instructions are the same bytes, 7164 differ only in the
  address or the immediate each names, and one reads a field of a structure
  at another offset; every branch and call lands at the same offset in both.
  Its strings and its device tree lie at other addresses.
- **The five loaders**, made from the 8888 OTA's U-Boot under Cheesecake's
  own key. The builder that makes them makes Cannoli's five from Cannoli's
  U-Boot byte for byte as published, and each of Cheesecake's declares the
  version stock's does.
- **The recovery image**, which firebreak's packer and the recovery tree's
  make alike from the same ramdisk over Cheesecake's stock boot image:
  13127680 bytes.
- **The seven files the root edits**, each edit applied to the 8888 image's
  own files. Four of them are byte for byte Cannoli 8349's.
- **The USB ids** of the rule: `1949:0670`, in the U-Boot payload, and
  `1949:0678`, in the system's `init.project.rc`.
- **The route's make stage**, run on a computer with nothing plugged in: from
  the pinned OTA and the four archives it made the recovery image and the
  five loaders, under the names the loader stage flashes.

What remains assumed is only that every Cheesecake is like those four. Until
each of the runs above has run, treat a first run of it as a test.
