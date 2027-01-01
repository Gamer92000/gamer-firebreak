# Contributors

These people reported, tested or changed firebreak. The README's
[Credits](README.md#credits) name the work firebreak builds on.

- [aenrione](https://github.com/aenrione) reported a Dot on 8888 that
  `unlock` rooted with no question about the eFuse
  ([echo-dot-assist#355](https://github.com/Gamer92000/echo-dot-assist/issues/355)).
- [apnar](https://github.com/apnar) brought the Echo Link (sapphire) into
  firebreak, tested kamakiri-sapphire on two Links, and gave Rortiz2 the 2018
  images it is built from, while making
  [sendspin-link](https://github.com/apnar/sendspin-link), a Sendspin player
  that replaces Fire OS on the Link. Its install starts with a firebreak
  backup, and firebreak puts Fire OS back.
- Astronaut Jones reported an Echo Dot (3rd Generation) Refresh whose unlock
  stopped at an unexplained IDME read
  ([#246](https://github.com/bboe/firebreak/pull/246)), and that an unlisted
  older Fire OS 6 build stopped `unlock`
  ([#250](https://github.com/bboe/firebreak/pull/250)).
- [Bakey Zhang](https://github.com/yes999zc) unlocked a Dot whose LK predates
  `lk_build_desc` ([#79](https://github.com/bboe/firebreak/pull/79)).
- bedbug1226 reported that a held Echo Dot (3rd Generation) missed its bootrom
  on Windows, and tested the fix
  ([#245](https://github.com/bboe/firebreak/pull/245)).
- [Bluecube](https://github.com/PurpFrame) reported a run with no cache
  directory ([#61](https://github.com/bboe/firebreak/issues/61)).
- [BuroShi](https://github.com/BuroShi) reported a Cannoli whose TWRP did not
  show on USB from a Windows checkout with CRLF scripts
  ([#4](https://github.com/Gamer92000/gamer-firebreak/pull/4)).
- [chelming](https://github.com/chelming) read the bootloader's version in
  the stock backups of eight Dots, all of 8349's own build
  ([echo-dot-assist#321](https://github.com/Gamer92000/echo-dot-assist/issues/321)).
- [chrismaddahl](https://github.com/chrismaddahl) reported a Cannoli run that
  ended in `SerialException` a second after the bootloader answered
  ([echo-dot-assist#379](https://github.com/Gamer92000/echo-dot-assist/issues/379)).
- [Dajwitt](https://github.com/Dajwitt) found TLP's wait on a new USB device
  as a possible cause of that failure, and reported two Dots rooted once
  TLP's configuration was adjusted
  ([echo-dot-assist#379](https://github.com/Gamer92000/echo-dot-assist/issues/379)).
- Ddraiga reported a `report` on an Echo Dot (2nd Generation) in TWRP that
  could not tell which Echo it was
  ([#285](https://github.com/bboe/firebreak/pull/285)), and a stop with no
  advice when the Echo did not reconnect
  ([#286](https://github.com/bboe/firebreak/pull/286)).
- [filip-pr](https://github.com/filip-pr) found why a bootloader that names
  itself `U-Boot 2019.04-gb8c5f60` refused the jump, the checksum taken
  after the upload, and rooted a Dot from a Raspberry Pi 3B+ once it was
  taken earlier
  ([echo-dot-assist#321](https://github.com/Gamer92000/echo-dot-assist/issues/321)).
- [FixupElectronik](https://github.com/FixupElectronik) read a crumpet's
  bootrom and flash in
  [echo-dot-assist#135](https://github.com/Gamer92000/echo-dot-assist/issues/135),
  which showed why that unlock stopped
  ([#246](https://github.com/bboe/firebreak/pull/246)).
- [gordon333](https://github.com/gordon333) reported a Dot whose bootloader no
  fastbrick image unlocks
  ([#73](https://github.com/bboe/firebreak/issues/73)).
- [Ian Duffy](https://github.com/imduffy15) sent the sizes and hashes of a
  factory Cannoli's firmware, older than every surveyed build and taken to be
  the 2022 launch firmware
  ([#1](https://github.com/Gamer92000/gamer-firebreak/pull/1)).
- IanC reported that an unlisted older Fire OS 6 build stopped `unlock`
  ([#250](https://github.com/bboe/firebreak/pull/250)).
- [InertialStarDust](https://github.com/InertialStarDust) reported a Dot
  rooted with no working Action button, and four more Dots, three of them
  on the earlier route
  ([echo-dot-assist#289](https://github.com/Gamer92000/echo-dot-assist/issues/289)).
- [J-mox-lab](https://github.com/J-mox-lab) reported a Laser install from end
  to end
  ([echo-dot-assist#389](https://github.com/Gamer92000/echo-dot-assist/issues/389)).
- [Jonas Wolf](https://github.com/jwtue) rooted a Laser with the OS
  builder's bundle, built in WSL2 and flashed from native Windows 11
  ([#7](https://github.com/Gamer92000/gamer-firebreak/issues/7)), reported
  the Windows flash stop and wrote its fix with the Windows driver notes
  ([#8](https://github.com/Gamer92000/gamer-firebreak/pull/8)), and wrote
  the first pure-Python ext4 writer, on which `firebreak/ext4.py` is built
  ([#9](https://github.com/Gamer92000/gamer-firebreak/pull/9)). Found CRLF
  scripts in a Cannoli recovery built on Windows
  ([#14](https://github.com/Gamer92000/gamer-firebreak/pull/14)), and
  reported in #12 a Cheesecake on the launch firmware whose light ring
  stays dark, and that a layer's mirror script found no `sh` on Windows
  ([#12](https://github.com/Gamer92000/gamer-firebreak/issues/12)).
- [jonasmaertens](https://github.com/jonasmaertens) reported three Cannoli
  installs from Arch Linux
  ([echo-dot-assist#399](https://github.com/Gamer92000/echo-dot-assist/issues/399)).
- [Julian Imhof](https://github.com/Gamer92000) asked for root adb that any
  computer can use, over USB and Wi-Fi
  ([#282](https://github.com/bboe/firebreak/pull/282)), and for `unlock --to`
  to leave one exact build.
- [ltorres6](https://github.com/ltorres6) reported three Dots whose light
  ring stayed dark with 8349's bootloader over the launch firmware's SCP
  ([echo-dot-assist#271](https://github.com/Gamer92000/echo-dot-assist/issues/271)).
- [mads03dk](https://github.com/mads03dk) reported the port in use on a
  Laser
  ([echo-dot-assist#389](https://github.com/Gamer92000/echo-dot-assist/issues/389)).
- [mbaryol](https://github.com/mbaryol) reported the missing fastboot driver
  on Windows ([#72](https://github.com/bboe/firebreak/issues/72)).
- momro reported a radar run that stopped at `waiting for TWRP` on a USB path
  that lost fastboot's replies, and asked whether a power cycle needs a
  button held.
- [Pascal76480](https://github.com/Pascal76480) reported an Echo Dot (3rd
  Generation) that fell back to its bootrom, and the wrong advice the run gave
  ([#338](https://github.com/bboe/firebreak/issues/338)).
- [peteh](https://github.com/peteh) reported a Cannoli whose run ended in a
  traceback when the bootloader's port failed while its loader was sent, and
  one whose preloader never enumerated until another power supply was used
  ([echo-dot-assist#263](https://github.com/Gamer92000/echo-dot-assist/issues/263)).
- [Peter Petrov](https://github.com/dilirity) proposed the Homebrew uv formula
  ([#187](https://github.com/bboe/firebreak/pull/187)).
- [Reddol](https://github.com/Arjenlodder) tested `main` on Windows after
  #14 and had TWRP answer without #4's changes, and reported that a layer's
  mirror script found no `sh` there
  ([#4](https://github.com/Gamer92000/gamer-firebreak/pull/4)).
- [scruffyOrc](https://github.com/scruffyOrc) reported the first Dot on
  rooted 8888, from native Windows
  ([echo-dot-assist#355](https://github.com/Gamer92000/echo-dot-assist/issues/355)).
- [SebbyTeaDev](https://github.com/SebbyTeaDev) reported a stock Dot on
  8349 whose image build stopped on a SquashFS block that does not
  decompress
  ([echo-dot-assist#399](https://github.com/Gamer92000/echo-dot-assist/issues/399)).
- [sskerry](https://github.com/sskerry) recorded a refused jump on a
  bootloader that names itself `U-Boot 2019.04-gb8c5f60`, and took the
  loaders on that Dot once the checksum was taken before the listener
  ([echo-dot-assist#321](https://github.com/Gamer92000/echo-dot-assist/issues/321)).
- [szymon3](https://github.com/szymon3) reported a Cannoli install on a stock
  Dot on 8349
  ([echo-dot-assist#399](https://github.com/Gamer92000/echo-dot-assist/issues/399))
  and a Laser install from end to end
  ([echo-dot-assist#398](https://github.com/Gamer92000/echo-dot-assist/issues/398)).
- [Th0masMa](https://github.com/Th0masMa) reported an Echo Dot (2nd
  Generation) that `twrp` left on amonet v2's bootloader over amonet v1.1.0's
  partition table
  ([EchoMuse#1350](https://github.com/wilbowes/EchoMuse/issues/1350)).
- [Wil Bowes](https://github.com/wilbowes) reported that Homebrew has no uv
  cask.
- [Wildtimo](https://github.com/Wildtimo) reported the port in use on a
  Laser
  ([echo-dot-assist#389](https://github.com/Gamer92000/echo-dot-assist/issues/389)).
