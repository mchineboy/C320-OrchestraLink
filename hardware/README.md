# Two-machine timing fixture · Revision A

**Engineering review copy.** Build one Hub and two identical Desk assemblies. The schematic set addresses the timing and telemetry experiment. The two machines retain their own oscillators and independent supplies. The hub can request a beat and capture every parallel byte. Computer-to-computer job transfers, long cables, controller firmware and PCB layout remain subsequent work.

[Two-sheet PDF](C320-RevA.pdf) · [Combined BOM](C320-RevA-BOM.csv) · [Desk source](Desk.kicad_sch) · [Hub source](Hub.kicad_sch) · [Bench procedure](../docs/bench.md)

Open `Hub.kicad_pro` and `Desk.kicad_pro` separately in KiCad 10. Keep the entire directory together, including `sym-lib-table` and `C320.kicad_sym`. Repeated references such as JP1 belong to separate assemblies. The schematics also embed their symbols. Standard KiCad footprints are provisional. Desk J1 is a wired edge socket without a PCB footprint. Future layout must provide individual harness pads or a dedicated connector. No fabrication or assembly release has been made.

## Parts and wiring

The CSV combines 40 hub parts and 63 per desk, giving **166 fitted items across 22 assembly lines**. Nine kit lines cover the harnesses, power and loose shunts. Test pads require no purchased parts. The board substrates, lab instruments, tools and the two computers are outside this parts list. Links point to manufacturer data or distributor searches. Check lead times, packaging and actual mechanical fit before buying.

Use a dedicated, floating three-AA alkaline holder on each Desk. Each holder connects to its own J3, positive on pin 1. Hub power comes only from the Pico H USB port. A shared DC supply with common negatives defeats the isolation. Keep all three JP1 headers open at first.

| From | To | Connection |
|---|---|---|
| C64 A user port | Desk A J1 | Keyed 2 × 12, 3.96 mm edge socket, supported harness ≤50 mm |
| C64 B user port | Desk B J1 | Same mapping, independent local ground |
| Desk A J2 | Hub J1 | Straight 20-way keyed IDC, target 125 mm |
| Desk B J2 | Hub J2 | Same cable and length |

The connector pin numbers on J1 of each Desk refer to **Commodore contact IDs**. Check the numbered and lettered faces and the two actual slot positions against the unpowered board. Do not transfer a connector maker's view of the termination face directly to the C64. Use a continuity fixture to verify orientation, each contact and inter-contact isolation. Individually insulate every unused eyelet, especially positions 2, 10 and 11. Keep the assembly mechanically supported. Never mate or remove it under power.

| User-port contacts | IDC pins | Hub GPIO A / B | Direction |
|---|---|---|---|
| C D E F H J K L = PB0…7 | 1 3 5 7 9 11 13 15 | 0…7 / 9…16 | Data toward Pico |
| M = PA2 | 17 | 8 / 17 | Falling strobe toward Pico |
| B = /FLAG2 | 19 via isolated sink | Shared GP18 gated by GP19 | Positive cable pulse pulls FLAG2 low |
| A N 1 12 | No direct path | None | Local C_GND only |
| 2 through 11 | No path | None | Leave insulated, including both AC pins |

On IDC, even pins 2 through 18 are H_GND returns. Pin 20 powers the cable side of the two isolators from the hub. The 150 mm ceiling is a starting test limit. The digital isolators have fast edges even at a low packet rate. Keep return conductors in place. Scope overshoot, crosstalk and timing before increasing length. No raw CIA signals leave a desk.

## How the protection works

### PB0…7 and PA2

Each signal first sees a ground-referenced TPD4E1U06 ESD channel, followed by 1 kΩ series resistance and a 100 kΩ pull-down at an SN74LVC3G17 Schmitt input. These three triple buffers replace the preliminary octal-buffer proposal. Their 5.5 V input capability, hysteresis and partial-power-down specification suit slow vintage edges. The 3.0 V rail is deliberate. U4 and U5 forward nine buffered signals across separate dielectric barriers to the hub-side 3.3 V domain. There is no return driver on any PB or PA2 trace.

At the original MOS 6526 high-output test point of 2.4 V, allowing 5 µA powered input leakage gives approximately (2.4 V − 0.005 V) × 100/101 = 2.37 V at the buffer. The 3.0 V data-sheet row has a 1.87 V maximum rising threshold. At 0.4 V low, the corresponding upper estimate is 0.401 V versus 0.84 V minimum falling threshold. This leaves roughly 0.50 V high and 0.44 V low at nominal rail, before tolerances, ground movement and transients. At 5.25 V the resistive branch takes about 52 µA. Even allowing 10 µA buffer leakage leaves room below the CIA 200 µA sourcing test condition. Verify total current including ESD leakage and attached probes at the actual voltage. Do not extrapolate a guaranteed threshold over supply and temperature from a single table row.

At 20 pF assumed input-side capacitance after the resistor, the 1 kΩ filter time constant is about 20 ns. Verify the actual wire and input load against the nominal six-CPU-cycle PB-to-strobe interval. The 47 Ω series parts damp the isolator outputs. The hub adds 1 kΩ before each Pico input to limit accidental contention. The PIO program must keep GP0…17 in input mode and wait for strobe high before accepting the next falling edge. Discard startup transitions and an incomplete first burst.

### FLAG2

Hub U1 gates the positive GP18 tick with GP19 through the normally open hub jumper. Pull-downs define inactive inputs during reset. Two separate 100 Ω series resistors feed IDC pin 19. Desk R28 holds the cable input low when disconnected. U5 channel D crosses in reverse. Use **ISO7741F**, whose default output is low. U6 disables OUTD through EN1 until the local supply clears its 2.79 V threshold and nominal 20 ms release delay. During disable, R30 holds Q1 off. R29 limits gate charging current. The AO3400A drain reaches FLAG2 only through R31 and the normally open Desk jumper. No adapter rail pulls FLAG2 high.

At a measured 1 mA pull-up current, R31 contributes about 0.10 V to the asserted low. A 2 mA load contributes about 0.20 V. At 4 mA the resistor alone reaches 0.40 V, so stop and review. FLAG2 is a separate input. Do not apply the PB pull-up specification to it. The original MOS scan omits a clear maximum VIL for this input. Establish the fitted CIA's valid input levels and the motherboard's idle bias before enabling the sink. A floating line, a slow release or a low outside the qualified range blocks connection. The 100 Ω resistor provides damping and a measurable current drop. It cannot protect against a miswired power pin.

The active-high command is level-sensitive. A stuck-high output can hold FLAG2 low until disarmed. A running probe times out after roughly 20 ms without a new edge. The AND gate is not a pulse-width watchdog. Keep the hub disarmed through any power transition, rearm only with TICK low, and verify cold start, brownout and USB reset on dummy loads.

### Power and fault boundaries

Each desk has a 200 mA hold PPTC, series Schottky diode and 3.0 V TPS7A20 regulator. D7 pin 1 is the cathode and feeds VIN. The symbol models this terminal as the source of the post-diode rail for ERC. Check polarity against the physical marking. Require VIN ≥3.4 V under load and replace depleted cells. Use at least 1 µF effective capacitance at the regulator input and output after ceramic bias derating. Budget 50 mA per desk battery and 30 mA per hub branch for initial fixture tests. These are provisional test budgets. The two isolators together specify roughly 11 mA maximum on side 2 in their 3.3 V DC test rows. Measure switching current, USB inrush and voltage drop through the PPTCs.

Keep H_GND and C_GND physically separate across U4 and U5. Both desks use the same local net names because they are copies of one design. Never join the two C_GND nets. Route ESD returns to their own planes at the connectors. The PPTCs respond to sustained overcurrent, not brief ESD or fast shorts. The ESD arrays do not qualify the complete device against a standard. This is low-voltage functional isolation. Grounded probes and interconnected audio equipment can bypass it.

## Before involving a C64

1. Verify footprints against package drawings and check each cable contact end to end. Confirm isolation with everything off. Remove all jumpers.
2. Substitute local dummy drivers on PB and PA2. Sweep valid low and high levels and check leakage with either side off. Verify all 256 byte values through both paths. Test strobe capture and the expected fail-low state on loss of input-side power.
3. On each isolated dummy fixture only, simulate FLAG with a current-limited local 5 V source and a 4.7 kΩ pull-up. Exercise open and closed Desk JP1, then the hub enable. Observe the drain on both sides of R31. Check differential delay under 25 µs across at least 1,000 pulses. Repeat with the measured board-equivalent load. Disconnect all simulated sources before fitting a computer.
4. Apply the [bench acceptance procedure](../docs/bench.md) first to one machine with Desk JP1 open. Check each machine separately before a paired test. Keep the cases closed until mechanical clearance and the risk of shorting nearby conductors have been addressed.

## Reproduce the design checks

Run `python3 tools/check_hardware.py` from the repository root. Set `KICAD_CLI` to the KiCad executable path if it is outside PATH. With KiCad 10.0.9 both sheets passed ERC with zero errors and zero warnings. The checker re-exports XML, traces the input pin order, checks FLAG2 isolation and the pulse assignments, and checks BOM references, MPNs, footprints and counts. It cannot verify physical orientation, component authenticity, analog levels or layout.

## Component references

- [MOS 6526, pages 3 and 5–7](https://www.emuverse.ru/downloads/datasheets/peripherals/PIA/6526/mos_6526_cia.pdf) and [Commodore contact mapping](https://www.c64-wiki.com/wiki/User_Port)
- [SN74LVC3G17 thresholds and Ioff](https://www.ti.com/lit/ds/symlink/sn74lvc3g17.pdf) and [TPD4E1U06 pin assignment](https://www.ti.com/lit/ds/symlink/tpd4e1u06.pdf)
- [ISO7760F](https://www.ti.com/lit/ds/symlink/iso7760.pdf) and [ISO7741F](https://www.ti.com/lit/ds/symlink/iso7741.pdf), especially the direction, default state and enable tables
- [TPS3808 supervisor](https://www.ti.com/lit/ds/symlink/tps3808.pdf), [TPS7A20 regulator](https://www.ti.com/lit/ds/symlink/tps7a20.pdf), [AO3400A MOSFET](https://www.aosmd.com/res/datasheets/AO3400A.pdf)
- [Pico H pinout and power](https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf), [SN74LVC1G08](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf) and [EDAC 305 series](https://files.edac.net/edac/content/series/og/English/EDAC%20305%20315%20355%20Series%20Card%20Edge%20Connectors%20English%20Ordering%20Guide.pdf)
