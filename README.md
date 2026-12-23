# C320 OrchestraLink

**The Silicon Philharmonic** is an experiment in making physical Commodore 64s play together. Each 6510 runs its own score or compute job. Each SID makes its own sound. A conductor distributes time and routes messages. The name comes from the original five machines and their combined 320 KiB of RAM.

[Engineering feasibility study](docs/feasibility.md) · [Two-machine bench plan](docs/bench.md) · [The Silicon Philharmonic on YouTube](https://www.youtube.com/@mchineboy)

![VICE capture of desk zero showing the 64 bytes transmitted by the 6510](docs/vice.png)

*Actual NTSC x64sc output from the diagnostic program. The last byte is a test marker.*

## Phase 2 hardware

[KiCad projects and circuit notes](hardware/README.md) · [Schematic PDF](hardware/C320-RevA.pdf) · [Two-machine BOM](hardware/C320-RevA-BOM.csv)

Revision A uses one Pico H hub and two identical floating, battery-powered user-port adapters. Each adapter isolates eight data bits, the strobe and the reverse timing channel. All three arm jumpers start open.

## What works today

The original seven-machine VICE performance of Thomas Tallis’s *Spem in alium* used 40 of 42 oscillators. This repository starts the physical implementation with a new single-SID diagnostic, a capture verifier, a timing model and a procedure for measuring two machines. The existing concert player, third-party scores, media and ROMs are outside this distribution.

**Hardware status** is schematic review. The user-port circuits, synchronization accuracy and audio path still need bench validation. Do not cross-wire computers or attach a bare microcontroller to a user port.

## Run locally

Use Python 3.10+ and Make. The assembly build needs ca65 and ld65 from cc65. Emulator checks use a POSIX host, VICE x64sc with its own C64 ROMs and a raw user-port printer device. Tested with VICE 3.10 on macOS.

```sh
make budget                 # drift and bandwidth calculations
make test                   # standard-library tests, CPU tests optional
make all                    # two raster and two external-clock PRGs
make vice                   # check both raster streams and capture screens
python3 -m venv build/venv
build/venv/bin/python -m pip install py65==1.2.0
make cpu PYTHON=build/venv/bin/python
```

Set `X64SC` to an absolute path if needed. The PRGs load at $1000. The raster builds run independently. The FLAG builds wait silently for a falling edge and require a reviewed interface. See the [test procedure](docs/bench.md) before using physical equipment.

## Roadmap

1. Establish whether two unmodified machines can sustain a shared beat under load. Measure bytes, gate writes and audio separately.
2. Add a protected return path. Round-trip the original six-byte compute protocol and compare ten queens against a matched single machine.
3. Scale to five, then seven isolated links. Publish schematics, layout, sourcing and fixture results after validation.
4. Qualify dual SIDs, multitrack recording, visualizer integration and a full performance.

Contributions are welcome. Include the board assembly number, VIC-II and CIA markings, clock mode, exact build and measurement method with timing reports. Share only original or redistributable test data. Keep ROMs, commercial arrangements and local captures out of commits.

## License

Code and documentation are licensed under the [GNU General Public License, version 3 only](LICENSE) (SPDX `GPL-3.0-only`). External projects retain their own licenses.
