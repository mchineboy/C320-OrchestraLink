# C320 OrchestraLink engineering feasibility study

December 2026 · Phase 1 · Proposed architecture, pending electrical tests

**Build a common beat first.** Use two stock NTSC C64s, one SID each, one conductor and two independent isolated pulse paths. Keep the existing parallel telemetry local to each machine. The first decision is whether the 6510 can hit a deadline while drawing and transmitting. A seven-port PCB and fourteen SIDs can wait until that is measured.

[Two-machine procedure](bench.md) · [Calculation script](../tools/budget.py) · [Primary sources and pin checks](#references)

## What the existing programs prove

These findings come from inspection of the original workspace and rechecking archived captures. The original implementation has two different links.

| Original source | Observation | Design consequence |
|---|---|---|
| `C320/cluster.s`, `Native/cluster.s`, `Bus/cluster.s`, `Bus/live.py` | The lead 6510 dispatches jobs. Six bytes carry destination, source, opcode, low and high payload, then CRC-8 polynomial $07, initial zero, MSB first. The sender switches DDRB. VICE stops the CPU at byte boundaries while the Mac relays data. | Preserve the jobs and checksums. Replace monitor stops with a bounded handshake. Avoid bidirectional PB drivers. |
| `Drums/player.s`, `Winter/player.s`, `Stage/player.s` | The native player writes the SIDs, updates graphics and strobes 64 bytes. Winter adds lighting derived from voice state. | Prioritize the SID gate. Drop a display update if time runs short. Derive lamps from captured bytes and actual gates. |
| `tallis/player.s` | `playing` waits for bit 7 of $D011 to rise and fall. The program decrements durations, applies ten-byte events, draws and reports. `now` is a 16-bit score index. CIA interrupts are masked. | Starting together leaves the seven local rasters free to diverge. Decouple score time from video. |
| `tallis/live.py` and `hall.c` | The raw printer device feeds a pseudo-terminal. The Mac checks desk and frame, aligns buffered data, then mixes equal 960-sample blocks across 14 channels. A visual delay compensates for playback queues. | Host queue spread measures scheduling and buffering. It cannot establish when physical SID writes occurred. |

### Rechecked results

The original verifier passed. A separate read-only [audit](../tools/audit.py) compared the first 34,994 packets from each of seven console captures with the corresponding audio-run streams, byte for byte. All 244,958 packets matched. It checked note, frequency at attack and release against 9,161 events, plus the first 16 bytes of 140 restart packets per desk. Five desks have ticks with **six simultaneous attacks**. This matters more to deadline testing than average throughput.

To repeat with a local archive, run `python3 tools/audit.py /path/to/tallis`. It expects `parts/score.json`, the seven `parts/partN.prg` files, `audioN.bus` and `fullN/print.dump`. No rehearsal sequences, private paths or third-party music are included.

**A reproducible serialization defect.** The legacy header is $BC, zero-based desk and little-endian score frame. Ten arrays of six bytes follow at offsets 4, 10, 16, 22, 28, 34, 40, 46, 52 and 58. They hold notes, energy, low/high frequency, low/high duration, waveform, pulse, attack/decay and sustain/release. The sixth sustain/release byte at offset 63 is then replaced by LF ($0A) for printer transport. Every rechecked packet ends in $0A. This happens after synthesis and does not change the SID writes. Keep the old decoder for existing captures, mark the field unavailable and send all 60 data bytes in the next player. Never split arbitrary payloads on LF. The new probe ends in $A5 to catch truncation or translation.

## Recommended instrument

1. **Conductor.** A Pico-class board generates a fractional-period hardware schedule, independent of USB and the Mac. Broadcast one identical stream to separate line drivers. Receive each desk on its own input. For two desks use RP2040. For seven use RP2350 or a small FPGA if PIO placement, DMA or simultaneous capture tests show insufficient margin. RP2040 has eight PIO state machines. One transmitter and seven receivers would consume all eight before other timing work.
2. **Desk.** Mount a short, keyed interface at each user port. Buffer PB0–7 and PA2 in one direction. Each local Pico samples on a validated PA2 edge, transfers into a ring via DMA, timestamps bursts and drives status lamps. FLAG2 receives an isolated active-low tick through a local sink. All SID synthesis and workload computation remain on the 6510.
3. **Cable.** For scaling, try 1 Mbaud 8N1 on two dedicated twisted pairs per desk, one per direction, using full-duplex differential transceivers. A TI ISO1432 at the desk separates the C64-side electronics from the cable domain. Supply both sides independently. Use a hub-referenced cable return only on the cable side. A common transmitted waveform can feed seven driver inputs, with individual cables and terminations. No passive star of differential pairs.
4. **Return data.** After pulse qualification, test CIA2 serial input on SP2/CNT2. Shift MSB first, sample on rising CNT, start at 10 kHz and send one byte per explicit 6510 ready credit. This avoids fighting PB outputs and overflowing the single received byte. Use a sole ICR reader that preserves simultaneous SDR, timer and FLAG bits. Require idle-high lines and hardware inhibit until the machine is armed. Measure pull-ups, transition times and behavior after reset before enabling this path.
5. **Host.** The Mac uploads a schedule, waits for readiness, collects counters and mixes audio. A USB stall can cost telemetry. It must never delay the next beat. Separate the real-time clock, transport queue and visualizer.

### Architecture choices

Costs below are relative for a small run. Latency entries are design expectations.

| Option | Timing and failure behavior | Cost and integration | Decision |
|---|---|---|---|
| RP2040 / RP2350 PIO at each port | Hardware sampling and scheduled edges, DMA absorbs bursts. Overrun remains observable. | Low parts cost, moderate firmware | First choice for capture and clocking |
| STM32 timers, DMA and UART | Strong capture/compare timing. Parallel sample routing and UART count depend on part. | Low to medium, more peripheral configuration | Good alternate with an existing toolchain |
| FPGA / CPLD | Predictable parallel channels. CPLD can enforce enables, FPGA adds FIFOs. Both still need level translation. | Medium to high development effort | Reserve for measured hub bottlenecks |
| Long TTL ribbon or a shared PB bus | Little serialization delay, excessive fault coupling, reflections and contention | Cheap cable, high risk to CIAs | Reject |
| Shared half-duplex RS-485 | Adequate bandwidth, but turnaround and a stuck driver affect every desk | Fewer line parts, more arbitration | Use independent full-duplex links instead |
| Switched Ethernet with local scheduling | Timestamped events can tolerate packet jitter with enough lookahead. Clock alignment requires extra work. | Higher stack, switch and interface burden | Useful upstream for a larger venue |
| Cartridge mailbox / dual-port RAM | High throughput, possible polling or IRQ. Needs address decoding and bus arbitration. | More board variants, SID expansion conflicts | Revisit if compute measurements justify it |
| Distribute a common oscillator | Can suppress frequency drift. Requires board-specific clock work and controlled reset phase. | High restoration and signal-integrity risk | Unnecessary for musical timing |

## Timing and transport budget

Use the original score constant 1,022,727.27 cycles/s divided by 17,095 cycles, giving **59.826105294 Hz** or **16.715111 ms**. This is the target score cadence. Identify early NTSC VIC revisions separately. Do not assume every NTSC raster has 263 lines of 65 cycles.

| Desks | Raw bytes/s | Framed bytes/s | Shared 1 Mbaud utilization, 8N1 |
|---:|---:|---:|---:|
| 1 | 3,829 | 4,786 | 4.79% |
| 2 | 7,658 | 9,572 | 9.57% |
| 5 | 19,144 | 23,930 | 23.93% |
| 7 | 26,802 | 33,503 | 33.50% |

A candidate wire frame uses 12 header bytes (version, kind, desk, length, 32-bit session and 32-bit tick), 64 payload bytes and CRC-16/CCITT-FALSE over header and payload. Use little-endian integers including the CRC, COBS encode the 78 bytes and append a zero delimiter. This takes 80 bytes, or 0.80 ms at 1 Mbaud. Independent links have the single-desk utilization. Reserve distinct frame kinds for telemetry, job, reply, control and fault. Reject malformed lengths, bad checksums, stale sessions and duplicate ticks. Track gaps. A desk-side CRC cannot detect a bit already sampled incorrectly from PB. Validate the known pattern at full speed and add a source checksum to the player if error rates demand it.

The 6510 sends one byte in at least 27 cycles except for the final untaken branch. The burst alone takes at least 1,727 cycles, 1.69 ms or 10.1% of the frame. Indexed page crossings, branch placement, packet construction, VIC steals and painting add time. PA2 goes low nominally six cycles after the PB write and stays low for six more. Capture once per falling edge after confirming setup and hold. PC2 pulses on *any* PB access, so it is a poor discriminator for this software. A 32-frame ring holds about 535 ms, or 2,560 bytes per desk at 80 bytes/frame. On overflow count drops, preserve fault reports and continue clocking.

### Drift and the deadline

Two independent clocks at opposite limits accumulate `2 × ppm × seconds / 1000` milliseconds of separation. These scenarios bracket plausible tolerances. A modern 14.31818 MHz crystal example specifies ±30 ppm at room temperature and a separate ±30 ppm stability term. Actual aging, trim, load and warm-up of each vintage board remain unknown.

| Per-machine error | Separation after 20 minutes | Growth in one score tick |
|---:|---:|---:|
| ±20 ppm | 48 ms | 0.67 µs |
| ±30 ppm | 72 ms | 1.00 µs |
| ±50 ppm | 120 ms | 1.67 µs |
| ±100 ppm | 240 ms | 3.34 µs |

A single start pulse is insufficient. At ±50 ppm, even a one-second correction interval admits 100 µs of relative drift. A tick every frame confines free-running growth to about 1.67 µs. Delivery jitter and 6510 work then dominate. A 16-bit running count wraps at 1,095.44 s. Keep a 32-bit monotonic hub tick, an independent loop-relative score position and a new session ID on rearm. The probe deliberately wraps its two-byte count.

**Proposed acceptance targets** are below 250 µs p99 and below 1 ms worst pairwise gate-write skew over 20 minutes, with zero missed, duplicated or misordered pulses. These are engineering goals. Allocate 25 µs for hub and link mismatch, 100 µs for local recognition and VIC stalls, 100 µs for staged gate writes and 25 µs reserve. Test every term. The current variable-length event loop can exceed the budget for six attacks. Predecode upcoming changes and commit control registers in fixed voice order on the tick. Avoid changing pitch on still-sounding voices prematurely. Compare actual gate writes under dense chords.

- **Musical time** follows the common falling edge. Poll the latched FLAG bit in a bounded wait first. A CIA2 NMI can shorten worst-case polling gaps later, but needs a dedicated vector, stack budget and RESTORE handling. SEI alone cannot mask NMI. CIA timers provide a watchdog and phase-error observations. Local free-run with gradual correction is a fallback only after fault policy is tested.
- **SID phase** remains local. Simultaneous gates do not reset oscillator accumulators or equalize analog envelopes, filter settings or pitch. Phase-coherent synthesis would be a separate hardware project.
- **Video** remains asynchronous. Paint the latest completed state on each local raster, allowing repeats or skips. Never wait a full raster after the common edge to play a note.

For the scalable link, use a fixed-length broadcast beacon in a reserved quiet slot. Capture the first start edge in hardware and validate the complete frame before scheduling FLAG at a fixed offset, for example 2 ms after that edge. Use a shared sender for all seven links. Abort the pulse on a bad or late beacon. Measure the added path separately against direct fan-out.

### Transport behavior

Preload parts locally. Queue control for a future tick and require readiness from all intended desks before start. Allow enough lead for the slowest SP2 transfer, initially two seconds. Pause releases gates and freezes score position while timing continues. Restart establishes a new session and clears state. Loop advances the epoch at a declared score boundary. Stop mutes immediately on receipt. A missing acknowledgment cancels a pending start. A missed beat mutes the affected desk and flags the conductor to stop the ensemble. Resynchronize at a known bar or from zero, never by firing a backlog of notes. The present probe only implements first-edge start and latched fault mute.

## Audio and compute

| SID arrangement | Capacity and tradeoff |
|---|---|
| Five or seven stock C64s | 15 or 21 oscillators. Best for checking timing and noise before expansion. |
| Seven dual-SID boards | 42 oscillators, closest to VICE. Require two independent outputs and positive decoding of $D400 and $D420. A stock address mirror does not create another chip. |
| Original 6581 and 8580 | Both use 5 V logic. Analog supplies differ, nominally 12 V and 9 V respectively. Match socket rail, filter capacitors, output bias, levels and cooling to the exact board and chip. Avoid blind swaps. |
| FPGA or modern SID-compatible substitutes | Can reduce original-chip demand. Qualify independent addressing, filters, envelopes, latency and separate audio paths for each model. A stereo feature alone does not prove independent stems. |
| Fourteen single-SID computers | 42 oscillators with stock audio, twice as many power, video and communication paths. |

Record two isolated mono line outputs per desk through a single clocked 16-input system, or expansion converters locked to one audio clock. Start at 24-bit/48 kHz. Fourteen packed channels use about 2.42 GB in 20 minutes. Save dry tracks and the stereo mix separately. Calibrate a common test note, leave at least 12 dB peak headroom, then measure idle noise, crosstalk, polarity and transient offsets. Use appropriately buffered, DC-blocked outputs, with line isolation where necessary. Never sum SID outputs by tying pins together. Keep the original desk/chip pan map and room processing on the Mac. Compare a recorded timing marker with gate writes before adjusting the visualizer delay.

For compute, route the six original bytes in a sequenced envelope. Acknowledge a job once, suppress duplicate execution, retry with a deadline and reject out-of-session replies. The Mac timestamps and routes. Machine 00 retains dispatch and aggregation. Compare matched cold boot and barrier-to-result separately, with at least ten alternating trials at one and five machines. Record per-desk cycles, blocked time, frame count, retries and median plus range.

| Archived job | Reference result | Traffic |
|---|---:|---:|
| Ten queens | 724 solutions | 8 messages / 48 bytes |
| Prime spiral through 10,000 | 1,229 primes | 8 / 48 |
| 80 × 64 fixed-point Mandelbrot | 1,813 retained pixels | 264 / 1,584 |

The original three paired console trials in `Bus/benchmark.txt` had median compute times of 17.255 and 3.711 seconds (4.65×). Boot-to-answer fell from 19.411 to 5.903 seconds (3.29×). The image workload is the better transport stress test. At 10 kHz serial input, 1,584 bytes on one receiver would take at least 1.27 seconds before handshakes. Measure that bottleneck before optimizing the hub. Add pi and distributed graphics after establishing reproducible baselines.

## Planning estimate

USD allowances for small quantities, excluding tax, shipping, vintage computers, existing tools, labor and audio unless listed. These are engineering estimates. Obtain distributor quotes after bench validation.

| Stage | Assumption | Estimated cost |
|---|---|---:|
| Two-machine timing fixture | $10–25 conductor, two $25–55 protected breakouts, $15–40 leads and supplies | $75–175 |
| Two complete data links | Add two $35–75 desk controllers, isolation and line interfaces, $25–70 hub line parts | $95–220 additional |
| Seven-desk small run | Seven $45–90 desk assemblies, $100–220 hub, $70–175 cables and enclosures | $485–1,025 total communications hardware |
| Iteration allowance | Two PCB spins, test fixtures and spare parts | $200–500 additional |
| Recording and synthesis | Clocked 16-input capture and isolation $500–1,500, seven dual upgrades $75–200 each | $1,025–2,900, subject to chip availability |

Budget 12–24 engineering hours for the initial fixture and measurements, 40–80 for reliable two-way links and 80–160 for seven-desk electronics and verification. Reprice after the two-machine gate. No fabrication package is released.

## References

- [Commodore 64 Programmer’s Reference Guide, chapter 6, pp. 360–362](https://www.commodore.ca/manuals/c64_programmers_reference/c64-programmers_reference_guide-06-input_output_guide.pdf) and [user-port connector cross-check](https://www.c64-wiki.com/wiki/User_Port).
- [MOS 6526 CIA data sheet, pp. 3, 5–8](https://www.emuverse.ru/downloads/datasheets/peripherals/PIA/6526/mos_6526_cia.pdf) for DC limits, port timing, FLAG, timers and serial mode. Check the actual fitted silicon.
- [TI SN74LVC244A](https://www.ti.com/lit/ds/symlink/sn74lvc244a.pdf), [ISO1432](https://www.ti.com/product/ISO1432) and [RS-485 termination](https://www.ti.com/lit/wp/slla545/slla545.pdf).
- [Raspberry Pi RP2040](https://www.raspberrypi.com/news/raspberry-pi-silicon-pico-now-on-sale/) and [RP2350 data sheet](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf).
- [Raltron reference crystal](https://www.raltron.com/webproducts/specs/CRYSTAL/AS-14.31818-20-3030-SMD-H32-TR.pdf), [VICE manual](https://vice-emu.sourceforge.io/manual/vice.pdf) and [SID pin and filter overview](https://www.c64-wiki.com/wiki/MOS_6581). Verify board-specific rails and decoding against the matching schematic before selecting an expansion.
- [Tektronix floating measurement guidance](https://download.tek.com/document/3MW-17773-1%20%20New%20Approach%20Floating%20Measurement%20App%20Note.pdf).
