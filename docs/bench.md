# Two-machine acceptance test

**Question** Can two freely running NTSC C64s write the same SID gate on a common beat while each sends a full packet and repaints the screen?

This is a measurement plan. The circuit is still at concept stage. Do not connect an unreviewed breakout to original hardware. The first test needs no dual-SID upgrade, serial return, shared ground between machines or long parallel cable.

## Electrical review before building

Check the board assembly, fitted CIA and VIC-II markings, connector orientation and the board-specific schematic. Confirm the key slots and contacts by continuity with power removed. The table identifies contacts by name. Check the mating face separately. Consult the [source documents](feasibility.md#references).

| User-port contact | Signal | Treatment |
|---|---|---|
| A, N, 1, 12 | Ground | Local desk reference only |
| C, D, E, F, H, J, K, L | PB0–PB7 respectively | C64 output to high-impedance buffer inputs only |
| M | PA2 | C64 strobe to separate input buffer. Falling edge samples PB. |
| B | /FLAG2 | Active-low tick, sink only. Confirm idle bias and edge shape on the exact board. |
| 6, 7 | CNT2, SP2 | Leave open for the first test. Future serial return after direction and pull-up checks. |
| 8 | /PC2 | Leave open. Pulses on PB reads and writes. |
| 2, 3, 4, 5, 9, 10, 11 | +5 V, reset, CNT1, SP1, ATN, 9 VAC, 9 VAC | No connections on this fixture. Physically exclude both AC contacts. |

**CIA limits.** The MOS NMOS 6526 sheet, page 3, specifies VOH ≥2.4 V at the 200 µA sourcing condition and VOL ≤0.4 V at the 3.2 mA sinking condition. Treat these as logic test conditions, never a general current allowance. The quoted 3.1 kΩ minimum, 5 kΩ typical port pull-up applies to port inputs. Do not assume that value for FLAG. The scan specifies VIH ≥2.4 V and leaves the VIL maximum blank. Resolve that ambiguity for the installed CIA before signing off a receiving circuit. Check the applicable speed grade too. The 1 MHz column's 1,000 ns minimum cycle exceeds the nominal NTSC CPU period of about 978 ns.

**Outbound.** Evaluate a 3.3 V SN74LVC244A plus a second channel package for PA2. Its 2.7–3.6 V supply row specifies 2.0 V minimum high and 0.8 V maximum low, giving nominal worst-case 0.4 V static margin in either direction before wiring and ground errors. Inputs accept up to 5.5 V, with partial-power-down support. Keep the CIA on the input side only. Bias unused buffer inputs, inhibit outputs during rail transitions and verify actual input slew, leakage, capacitance and noise. No LEDs, termination resistors or MCU GPIO directly on CIA outputs.

**Inbound.** For each desk use its own optically isolated open-collector stage across FLAG and local ground. Choose the part after measuring local idle voltage and pull-up current. Validate low voltage at worst-case sink load, release time, propagation spread and default-off behavior. If additional bias is needed, redesign it using the switched local C64 domain and reassess the no-power-contact fixture. Never pull up to an independently live rail. A sustained low gives only one falling edge. Glitches may masquerade as a beat. Hardware must hold off the sink during startup and watchdog reset.

**Power and wiring.** Use independent known-good protected C64 supplies. Provide separate isolated low-voltage supplies for active desk electronics. Prefer a short rigid breakout or a supported lead under 10 cm. Add strain relief, local decoupling, current limiting, ESD protection at accessible cable connectors, and power-good gating. Start with 1 m twisted pairs on the later differential link, then qualify 3 m and 5 m. Match each unidirectional pair to its cable at the receiving end, typically 120 Ω for 120 Ω cable. Check ringing and idle behavior. Never place that load on a CIA. Confirm ISO1432 bus power is provided separately from its logic side.

**Isolation also applies to instruments.** A common-ground analyzer, USB programmer, video lead or audio interface can bridge two isolated systems. Use isolated measurement channels or forward buffered markers across matched isolation barriers to one timebase. Calibrate path skew by injecting the same edge into both measurement paths. Keep protective earth intact. Never float a grounded bench scope by defeating its earth connection.

## Procedure

1. **Exercise a dummy load first.** Generate a nominal 20 µs low pulse every 16.715111 ms with a hardware timer or PIO. Use a fractional accumulator so rounding cannot accumulate. Fan out through independent stages, initially disabled. Check 1,000 pulses into simulated loads. Require clean single transitions, both receivers idle high, no power-up pulse and less than 25 µs differential delay. Verify all power orders, reset, unplugged cable and stalled controller. Reject unexpected rail rise, reverse current, out-of-limit levels or a fault propagating to the other channel. Measure leakage against component limits.
2. **Qualify one desk.** With power off, connect the reviewed receive-only PB/PA2 monitor and keep FLAG disabled. Disconnect unrelated peripherals. Load the matching `build/raster-0.prg` at its recorded address and run `SYS 4096`. Capture at least 20 MS/s for a short burst, plus scope measurements for edge quality. Confirm 64 falling PA2 edges, stable PB setup and hold, and the expected walking byte pattern. Check PB and PA2 on the CIA side as well as after buffering. Log actual high, low, rise, fall and overshoot. Repeat on desk 1.
3. **Change to external timing.** Reset and load `build/flag-0.prg` and `build/flag-1.prg` respectively. Run `SYS 4096` on each with the source disabled. Both should wait silently. Enable the burst only when both are ready. Start with 10 seconds, then 2 minutes, then more than 20 minutes. Collect on a common timebase. Run cold and warm and vary relative raster phase by restarting the pair at different times. The program takes over both CIAs and SID. Reset and reload to exit or rearm.
4. **Measure three distinct observables.** Record the source edge, local FLAG falling edges, first PA2 falling edges, sequence and packet correctness. The first strobe follows the SID control store by nominally 16 CPU cycles before stalls. It is a convenient proxy. Confirm gate timing separately using a reviewed high-impedance logic capture of writes to $D404, qualified by chip select, write direction, address and clock. Record isolated audio on a common converter clock, check onset by correlation and report attack variation separately. Keep levels low during initial tests.
5. **Stress and fault tests.** Remove a tick, add an early edge at 10 ms, hold a line low, reset one adapter and stall host reads. A timed-out probe should silence the SID, release PB and show a red border. Other desks must remain electrically independent. Restore via coordinated reset and rearm. Test cables and adapter faults at protected interfaces, never by shorting a CIA pin. Repeat with a dense six-voice player before accepting the full design.

The probe polls CIA2 ICR bit 4, masks interrupts, and uses one-shot Timer A loaded with $5000 for a roughly 20 ms timeout. A second observed edge with the timer high byte at least $18 is too early. The first edge starts the run. Polling can coalesce edges, so verify the external pulse count too. Pulse rejection is a diagnostic, not a complete noise filter. The 6510 sends $BC, desk, 16-bit little-endian sequence, 59 bytes of `(73*i + desk) mod 256` for i = 0…58, then $A5. It toggles a triangle gate every eight beats. The test pattern intentionally differs from the concert payload.

## Grade a capture

Keep raw edges and any bad bursts. Decode exactly 64 PA2 samples per desk per beat and compare with `tools.vice.packet(desk, tick)`. Report any missing or additional burst as a failure. Export a CSV with this exact header for the time check. The following rows illustrate the format only.

```csv
tick,hub_us,a_us,b_us,a_seq,b_seq
0,0,45,75,0,0
1,16715.111,16760.111,16790.111,1,1
```

Use the hub tick starting at zero. Times are absolute microseconds on one clock. Columns `a_us` and `b_us` are first PA2 edges. Use a separate export for direct gate writes. Each sequence is the actual decoded counter modulo 65,536. Never derive a missing desk counter from the hub.

```sh
python3 -m tools.skew capture.csv
```

Require at least 1,200 seconds between first and last timestamp (normally 71,793 rows), no gaps, no payload errors, per-desk response under 1 ms, p99 pairwise skew below 250 µs and maximum below 1 ms. The checker also rejects hub intervals more than 100 µs from nominal. It grades timing and sequence only. Record burst integrity, analog measurements and direct gate verification separately. Stream decoded records for a long run. Save high-rate traces around anomalies.

**Go/no-go.** If FLAG delivery diverges, correct the interface before rewriting the player. If gate timing varies with graphics, defer painting and stage writes. If audio alone diverges, inspect envelope and capture latency. A pass permits a two-way data prototype. It does not qualify a seven-machine board for production.
