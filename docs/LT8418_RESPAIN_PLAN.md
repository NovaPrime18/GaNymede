# LT8418 Gate-Driver Respin — KiCad Change Plan

**Project:** GaNymede (3-phase, 58 V max bus, 100 A peak, 20 kHz, EPC2361)
**Date:** 2026-12-07
**Status:** Plan — not yet executed
**Scope:** Replace U19/U20/U21 (TI LMG1210, WQFN-19) with the ADI LT8418 (12-ball WLCSP), remove the external bootstrap diodes, split the gate resistors, add low-side Schottky clamps, and update the BOM/CPL.

> **KiCad rule:** every change below goes through Konnect MCP tools (`sch_components`, `sch_wiring`, `library`, `pcb_components`, `pcb_routing`, `verification`, `manufacturing`). Do **not** text-edit `.kicad_sch`, `.kicad_pcb`, `.kicad_sym`, `.kicad_mod`, or the library tables. Execute this plan in a session whose agent preset exposes the Konnect tools — the current chat's preset does not.

---

## 0. Pre-flight — fix the stale library paths

The project moved from `/home/tj/GaNymede` to `/home/tj/GitHub/GaNymede`, but `sym-lib-table` and `fp-lib-table` still point at `/home/tj/GaNymede/libs/...`, which no longer exists:

```
(sym_lib_table ... (uri "/home/tj/GaNymede/libs/easyeda2kicad.kicad_sym") ...)
(fp_lib_table  ... (uri "/home/tj/GaNymede/libs/easyeda2kicad.pretty") ...)
```

The symbols are cached in the schematic so the design still displays, but any library edit, symbol replacement, or new footprint will fail to resolve. Repoint both to `${KIPRJMOD}/../libs/...` using Konnect `register_symbol_library` / `register_footprint_library` — not text edits — then verify with `list_symbol_libraries` / `list_footprint_libraries`.

Also note the existing footprints embed 3D-model paths under `/home/tj/GaNymede/libs/...`; those only affect the 3D viewer, not the electrical design, but fix them if you regenerate the footprints.

---

## 1. Decision

Use **LT8418ACBZ-R7** for all three phases. It is the best in-stock 100 V, 5 V half-bridge GaN driver for this job: it combines

- a **smart bootstrap switch** (no external diode, no bootstrap overcharge),
- **8 A sink / 0.2 Ω** pull-down (fast turn-off, so 20–30 ns dead time becomes safe),
- **4 A source / 0.6 Ω** pull-up,
- 100 V HS rating (58 V bus + margin), SW rated to −5 V,
- VCC OVLO at 6.0 V (protects the 6 V-max EPC2361 gate),
- independent INT/INB inputs, matching the existing firmware.

Supplier: **DigiKey** (4,159 in stock at the time of writing; £3.99 / ~€4.50 each). LCSC lists it as **C22450844** but has 0 stock, so the BOM keeps the LCSC number for reference and the DigiKey number for ordering.

---

## 2. Failure analysis — why the high side is dead

Observed sequence (now confirmed):

1. 20 ns dead time was in use. An RL measurement in VESC made the motor buzz, then a pop/smoke — one event, not two.
2. One EPC2361 ended up with **all pins shorted** (drain–source–gate), which made all three phases read shorted.
3. The FET was replaced; the board still had no high side. Two drivers show **0 V on the bootstrap cap**; one shows 5 V but no HO. Low side works on all three.
4. D6–D8 and C74–C76 all measure good. The damage is inside the three LMG1210s.

Interpretation — one causal chain:

- **20 ns < the LMG1210's turn-off time.** With ~3 A sink and the single 2.2 Ω resistor on both edges, turn-off takes ~40–50 ns. A 20 ns command means the opposite FET turns on while this one is still conducting: shoot-through.
- The shoot-through at 58 V **melted the FET die**; all pins shorted. That is a die-level failure, not a gate-oxide or package failure.
- The all-pins short tied the gate to the power node. Depending on which pad welded first, HO saw either a 58 V step (gate–drain) or a hard short to HS (gate–source); the IC's output stage and level shifter took the hit. The 2.2 Ω gate resistor limited the current but not the voltage.
- The two 0 V bootstrap channels are the **internal BST switch/ESD structure open inside the IC**, not D6 — the external diode and cap are good. The third IC has a working BST path but a dead high-side output/level shifter.
- D6/C74 surviving while the ICs died is consistent with the fault entering through the gate/HS pins, not through the bootstrap diode.

So there is one lesson, not two:

**A 20 ns dead time was shorter than the gate drive's turn-off time. The shoot-through melted the FET, and the melted FET killed the drivers.** The LT8418's 8 A sink and 0 Ω turn-off is what makes 20–30 ns safe; a tougher driver alone would not have survived a melted FET either.

Other weaknesses worth fixing while the board is open:

- **Cboot is 1 µF against only ~1–2.2 µF of local VDD decoupling.** TI asks for VDD ≥ 5 × Cboot; below that, recharging the bootstrap can pull VDD into UVLO. The new design uses 100 nF Cboot and 4.7 µF local VDD per driver (~47:1).
- **D6–D8 are BAT46WS (150 mA).** They survived this event, but they are marginal for a 1 µF bootstrap cap; the LT8418 deletes them.
- **No low-side Schottky**, so the switch node's negative excursion stresses the BST pin directly.
- **Single 2.2 Ω gate resistor on both edges**, so there is no fast turn-off path.

The old board is not worth repairing: all three drivers are suspect and the FET is gone. Keep it for mechanical fit checks only.

---

## 3. Target specification

| Parameter | Value |
|---|---|
| Bus voltage | 58 V max |
| Phase current | 50 A continuous, 100 A peak |
| Switching frequency | 20 kHz nominal (10–40 kHz range) |
| Gate drive | 5 V, 0 V off |
| FET | EPC2361, Qg 28 nC typ / 34 nC max, Rg 0.4 Ω, VGS max 6 V |
| Dead time | 100 ns at first power-up, then 50 → 30 → 20 ns after verification |
| Gate resistors | 1–2.2 Ω turn-on, 0 Ω turn-off |
| Driver supply | +5 V existing rail, 4.7 µF + 100 nF local per driver |
| Bootstrap cap | 100 nF X7R, BST–SW |
| HS/SW rating | 100 V, −5 V |

---

## 4. Part and package

| Item | Value |
|---|---|
| MPN | LT8418ACBZ-R7 |
| Package | 12-ball WLCSP, 1.67 × 1.67 mm, 0.26 mm balls, 0.4 mm pitch, 4 × 4 grid with the centre 4 balls removed |
| DigiKey | 505-LT8418ACBZ-R7CT-ND (cut tape), 505-LT8418ACBZ-R7TR-ND (reel) |
| LCSC | C22450844 — listed, 0 stock |
| Assembly | 0.1 mm stencil, **type 4 paste (20–38 µm) or finer**, hot plate (not hot air), vision/X-ray inspection |

The LT8418 has **no exposed pad** and no leads. That removes the LMG1210's worst assembly hazard (two exposed pads, 20 = VSS and 21 = HS, on different nets), but 0.4 mm balls need type 4 paste and accurate placement. ADI's datasheet explicitly warns that poor ball contact causes malfunction — X-ray or at least a good inspection microscope is required.

---

## 5. Schematic changes

### 5.1 New library parts

Create in `GaNlib` / `ThommysParts.pretty`:

- Symbol `GaNlib:LT8418` — 12 pins, pin numbers exactly the ball names (`A1`…`D4`). Suggested layout:
  - Left: `INT` (B4), `INB` (A4)
  - Right: `TGP` (D2), `TGN` (D1), `BGP` (B1), `BGN` (A1)
  - Top: `VCC` (A3, C4), `BST` (D3)
  - Bottom: `GND` (A2), `SW` (C1, D4)
  - No NC pins; the four centre balls do not exist.
- Footprint `ThommysParts:WLCSP-12_1.67x1.67_P0.4mm` — 12 pads on a 4 × 4 grid, 0.4 mm pitch, centre 2 × 2 depopulated. Use ADI's suggested land pattern from the package drawing; typical NSMD pad 0.20 mm Cu / 0.26 mm mask, 0.1 mm stencil.

### 5.2 LT8418 ball map

| Ball | Name | Function | Phase-U connection |
|---|---|---|---|
| A1 | BGN | bottom turn-off gate | R108 (0 Ω) → Q2 gate |
| A2 | GND | bottom driver return | Q2 source Kelvin (power GND at the FET) |
| A3 | VCC | 5 V supply | +5 V |
| A4 | INB | bottom PWM input | `/MCU/L_U` |
| B1 | BGP | bottom turn-on gate | R16 (2.2 Ω) → Q2 gate |
| B2 | — | no ball | — |
| B3 | — | no ball | — |
| B4 | INT | top PWM input | `/MCU/H_U` |
| C1 | SW | switch node | phase U switch node (Q1 source / Q2 drain) |
| C2 | — | no ball | — |
| C3 | — | no ball | — |
| C4 | VCC | 5 V supply | +5 V |
| D1 | TGN | top turn-off gate | R107 (0 Ω) → Q1 gate |
| D2 | TGP | top turn-on gate | R13 (2.2 Ω) → Q1 gate |
| D3 | BST | bootstrap supply | C74 (100 nF) → SW |
| D4 | SW | switch node | phase U switch node |

`A3` and `C4` are internally connected; `C1` and `D4` are internally connected. Tie both pairs on the PCB. `B2`/`B3`/`C2`/`C3` are not pins: the symbol and footprint have 12 pads only, so do not create NC pads for them.

### 5.3 Per-phase changes

| Function | Phase U | Phase V | Phase W |
|---|---|---|---|
| Driver | U19 | U20 | U21 |
| High-side FET | Q1 | Q3 | Q5 |
| Low-side FET | Q2 | Q4 | Q6 |
| `INT` net | `/MCU/H_U` | `/MCU/H_V` | `/MCU/H_W` |
| `INB` net | `/MCU/L_U` | `/MCU/L_V` | `/MCU/L_W` |
| Top turn-on resistor | R13 2.2 Ω (keep) | R15 2.2 Ω (keep) | R20 2.2 Ω (keep) |
| Top turn-off resistor | **R107 0 Ω (new)** | **R109 0 Ω (new)** | **R111 0 Ω (new)** |
| Bottom turn-on resistor | R16 2.2 Ω (keep) | R17 2.2 Ω (keep) | R19 2.2 Ω (keep) |
| Bottom turn-off resistor | **R108 0 Ω (new)** | **R110 0 Ω (new)** | **R112 0 Ω (new)** |
| Bootstrap cap | C74 **1 µF → 100 nF** | C75 **1 µF → 100 nF** | C76 **1 µF → 100 nF** |
| Local VCC cap | **C162 4.7 µF (new)** | **C163 4.7 µF (new)** | **C164 4.7 µF (new)** |
| Low-side Schottky | **D28 SS510 (new)** | **D29 SS510 (new)** | **D30 SS510 (new)** |
| Switch-node net | `Net-(U3-+)` | `Net-(U4-+)` | `Net-(U5-+)` |

### 5.4 What to delete

- U19, U20, U21 — LMG1210 (C2677136).
- D6, D7, D8 — BAT46WS bootstrap diodes.
- The LMG1210's DHL/DLH ties to +5 V (pins 5, 6), VIN tie (pin 2), NC pins (1, 11, 15), NC1 (14), and the two exposed pads (20 = VSS, 21 = HS). All disappear with the symbol.
- The old `Net-(U19-BST)`, `Net-(U19-HB)`, `Net-(U19-HO)`, `Net-(U19-LO)` nets (and V/W equivalents) are replaced by the new pin nets.

### 5.5 What to add

- R107–R112: 0 Ω, 0402, LCSC **C17168** (UNI-ROYAL, 10 M stock).
- C162–C164: 4.7 µF 25 V X5R 0805, LCSC **C1779** (Samsung, 2.2 M stock).
- D28–D30: SS510, 100 V 5 A SMA, IFSM 120 A, LCSC **C18199171**. Anode to Q2/Q4/Q6 source (GND), cathode to the switch node. This clamps the negative excursion during dead time and removes most of the reverse-conduction loss.
- Optional: 10 kΩ gate–source pulldowns at Q1/Q3/Q5 and Q2/Q4/Q6 (the LT8418 has 500 kΩ internal; add only if you want belt-and-braces).
- Optional: test points `TP3`–`TP8` for `U_BST`, `U_SW`, `V_BST`, `V_SW`, `W_BST`, `W_SW`. Strongly recommended for bring-up; the current board has only TP2.

### 5.6 Net naming

- Keep the existing phase switch-node nets `Net-(U3-+)`, `Net-(U4-+)`, `Net-(U5-+)` to avoid churn on the INA240/shunt/connector side.
- Name the driver-side nets `PhaseU_TGP`, `PhaseU_TGN`, `PhaseU_BGP`, `PhaseU_BGN` (and V/W), and the common gate nodes after the resistors `PhaseU_GH`, `PhaseU_GL`, etc. If Konnect auto-names them, rename for readability — the PCB is a respin anyway.

### 5.7 Wiring detail (phase U; repeat for V/W)

```
INT (B4)  ← /MCU/H_U
INB (A4)  ← /MCU/L_U
VCC (A3,C4) → +5V ;  C162 4.7µF → GND
GND (A2)  → Q2 source (Kelvin)
SW  (C1,D4) → phase U switch node (Q1 source / Q2 drain)
BST (D3)  → C74 100nF → SW
TGP (D2)  → R13 2.2Ω ─┐
TGN (D1)  → R107 0Ω  ─┴→ Q1 gate
BGP (B1)  → R16 2.2Ω ─┐
BGN (A1)  → R108 0Ω  ─┴→ Q2 gate
D28 SS510: anode Q2 source (GND), cathode Q2 drain (phase U)
```

Do not add a VCC→BST diode. The LT8418's internal smart switch replaces it; an external diode can overcharge the BST rail and damage the gate (ADI explicitly warns about this).

---

## 6. PCB changes

### 6.1 Footprint and placement

- Delete the LMG1210 footprint and all its pads/vias. The old part had two exposed pads at different nets; make sure no copper stub or via remains between the old pad 20 (VSS) and pad 21 (HS) locations.
- Place U19 within ~5 mm of Q1/Q2, U20 near Q3/Q4, U21 near Q5/Q6. The WLCSP is 1.67 mm, so it can sit much closer than the 3 × 4 mm QFN.
- Orientation: A1 (BGN) toward the low-side FET, D3 (BST)/C1 (SW) toward the high-side FET.
- No thermal pad, no thermal vias required. Stitch GND around A2.

### 6.2 Gate loops

- **Top gate:** TGP → R13 → Q1 gate; TGN → R107 → Q1 gate. Return from Q1 source to the SW pin (C1/D4) must be a separate Kelvin trace, not the power phase plane. Keep the loop under ~5 mm².
- **Bottom gate:** BGP → R16 → Q2 gate; BGN → R108 → Q2 gate. Return from Q2 source to GND (A2) as a Kelvin trace.
- Put R13/R107 and R16/R108 within 2–3 mm of the driver and the FET gate pads. The 0 Ω turn-off resistor is the one that matters for shoot-through — keep its loop as short as possible.
- Do not share the gate return with the power source current. The EPC2361 source pads are the Kelvin point.

### 6.3 Bootstrap and supply

- C74 between D3 (BST) and C1/D4 (SW), loop < 2 mm.
- C162 (4.7 µF) + the existing 100 nF within 2 mm of A3/C4; return to A2.
- The existing 2.2 nF phase snubber (C201/C202/C203) stays.

### 6.4 Low-side Schottky

- D28 across Q2: anode at Q2 source (GND), cathode at Q2 drain (switch node). Short, wide loop; it carries the dead-time current.
- Place it immediately next to Q2, not at the phase connector.

### 6.5 Clearance / creepage

58 V max, so the existing 0.2 mm+ clearances are fine. The only new high-dv/dt node is the SW/BST pair; keep the BST cap loop tight.

---

## 7. BOM / CPL changes

| Ref | Value | Footprint | LCSC | DigiKey | Qty | Action |
|---|---|---|---|---|---|---|
| U19–U21 | LT8418ACBZ-R7 | WLCSP-12 1.67×1.67 P0.4 | C22450844 (0 stock) | 505-LT8418ACBZ-R7CT-ND | 3 | add |
| R107–R112 | 0 Ω | 0402 | C17168 | — | 6 | add |
| C162–C164 | 4.7 µF 25 V X5R | 0805 | C1779 | — | 3 | add |
| D28–D30 | SS510 100 V 5 A | SMA | C18199171 | — | 3 | add |
| C74–C76 | 100 nF 50 V X7R | 0402 | C307331 | — | 3 | change value (was 1 µF) |
| D6–D8 | BAT46WS | SOD-323 | — | — | 3 | **remove** |
| U19–U21 | LMG1210 | WQFN-19 | C2677136 | — | 3 | **remove** |
| R13, R15, R16, R17, R19, R20 | 2.2 Ω | 0402 | existing | — | 6 | keep |

Also update `GaNymede/production/bom.csv`, `GaNymede/production/positions.csv`, and the iBOM after the PCB edit. The LT8418 line should carry both the LCSC number (for reference) and the DigiKey number (for ordering); do not let the assembler substitute the LMG1210.

The LT8418 has **no LCSC stock**, so a JLC/LCSC assembly run cannot place it. Mark U19–U21 as DNP in the JLC BOM and hand-place them from the DigiKey cut tape (or consign a reel).

---

## 8. Firmware and bring-up

### 8.1 Dead time

The LT8418 has **no interlock** (same as the LMG1210 in independent-input mode). The firmware dead time is the only shoot-through protection.

1. Start at **100 ns** on the first power-up of the new board — not 20 ns. The previous 20 ns attempt is what melted the FET.
2. Scope `INT`/`INB` at the driver pins (B4/A4), both channels, 20 ns/div. Confirm the dead time is on **both** edges and there is no overlap.
3. Reduce to 50 ns, then 30 ns, then 20 ns only after the gate fall time is under ~15 ns and the DC-bus current shows no spike at either edge. With 0 Ω turn-off and 8 A sink, 20–30 ns should be clean.
4. Do not go below 20 ns without a current probe on the bus. If 30–50 ns is the clean floor, stay there — the extra loss is small compared with a FET/driver failure.

### 8.2 RL detection / first spin

- Run detection at **12 V bus**, not 58 V, with a conservative current limit.
- Verify the motor parameters and phase order before running detection. The buzz is normal; the pop was not.
- Add a software overcurrent trip well below the hardware limit, and make sure it acts within a few µs.
- First power-up sequence:
  1. 5 V only, no bus: check VCC = 5 V, all outputs low, no heat.
  2. 12 V bus, 1 kHz, 5 % duty into a resistive load or a locked motor: check `HO–SW` = 0–5 V, `SW` = 0–12 V, dead time, no ringing above 20 V.
  3. 58 V bus, 20 kHz, 10 A, then 50 A: check switch-node overshoot (< 90 V), driver temperature (< 80 °C), and the low-side Schottky current.

---

## 9. Verification / acceptance

- [ ] ERC clean (no unconnected pins other than the four no-ball positions).
- [ ] Netlist check: U19 `A4 = /MCU/L_U`, `B4 = /MCU/H_U`, `A1/A2/B1/D1/D2/D3/C1/C4` as in §5.2.
- [ ] DRC clean; no copper stub between the old LMG1210 pad 20/21 sites.
- [ ] Footprint X-ray/vision: all 12 balls wetted, no bridging; A3/C4 and C1/D4 pairs connected.
- [ ] 5 V rail: VCC 4.9–5.1 V at each driver; BST–SW ≈ 5 V after the first low-side pulse.
- [ ] `HO–SW` 0–5 V, `LO–GND` 0–5 V, dead time as programmed.
- [ ] Switch node overshoot < 90 V at 58 V/50 A; no negative excursion below −2 V after D28–D30.
- [ ] Driver case temperature < 80 °C after 10 min at 50 A/20 kHz.
- [ ] BOM/CPL match the physical board; no LMG1210 or BAT46WS left.

---

## 10. Risks and open items

1. **WLCSP assembly yield.** 0.4 mm balls need type 4/5 paste, 0.1 mm stencil, hot plate, and X-ray. If first-pass yield is poor, the fallback is **STDRIVEG600** (SO-16) — but at 5 V it only sources ~1.3 A and cannot support 20–30 ns dead time, so you would be back to ~100 ns. Treat it as a fallback, not an equal.
2. **100 V margin at 58 V.** The LT8418 SW abs max is 100 V (110 V for 100 ms). Measure the switch-node ringing; if it exceeds ~90 V, slow the turn-on (2.2 Ω → 3.3 Ω) or add an RC snubber.
3. **No interlock.** Firmware dead time is the only protection. A firmware bug that overlaps INT/INB will destroy a phase.
4. **The FET-short root cause is confirmed: 20 ns shoot-through.** The LT8418 + 0 Ω turn-off + validated 20–30 ns dead time is the fix. No driver survives a melted FET, so the second layer is a fast current limit: run RL detection at low bus/current, and consider a hardware comparator that pulls INT/INB low (the LT8418 has no enable pin).
5. **Supplier.** DigiKey only for the LT8418; LCSC C22450844 is 0 stock. If you later need a single-source LCSC build, the STDRIVEG600 is the only leaded option with stock.
6. **Old board.** Not economically repairable: all three drivers are damaged internally (Appendix B) and the FET is gone. Keep it for mechanical fit checks.

---

## 11. Execution order (Konnect MCP)

1. `load_toolset("library")` — repoint `GaNlib` to `${KIPRJMOD}/../libs/...` (see §0), then create `GaNlib:LT8418` and `ThommysParts:WLCSP-12_1.67x1.67_P0.4mm`; register them.
2. `load_toolset("sch_components")` — replace U19/U20/U21; delete D6/D7/D8; add R107–R112, C162–C164, D28–D30; change C74–C76 to 100 nF.
3. `load_toolset("sch_wiring")` — rewire per §5.2/§5.7; delete the old HB/BST/HO/LO nets.
4. `load_toolset("sch_export")` — run ERC, export the netlist, verify the pin map.
5. `load_toolset("pcb_components")` — place the new footprints; remove the old ones.
6. `load_toolset("pcb_routing")` — route gate loops, SW Kelvin, BST cap, VCC cap, Schottky.
7. `load_toolset("verification")` — DRC; check the old pad 20/21 area for stubs.
8. `load_toolset("manufacturing")` — regenerate BOM, positions, Gerbers, iBOM.

Commit the plan and the resulting design as separate commits so the respin is reviewable.

---

## Appendix A — LT8418 key ratings (for the schematic notes)

| Parameter | Value |
|---|---|
| VCC | 3.85–5.5 V (UVLO 3.35 V falling, OVLO 6.0 V rising) |
| BST–SW | ≈ VCC, UVLO 3.1 V falling |
| SW | −5 V to 100 V (−5 V to 110 V, 100 ms transient) |
| BST | −0.3 V to 106 V |
| INT/INB | −0.3 V to 15 V, TTL, 200 kΩ pulldown |
| Drive | 4 A source / 8 A sink, 0.6 Ω / 0.2 Ω |
| Propagation | 10 ns typ, 1.5 ns matching |
| Package | 12-ball WLCSP, 1.67 × 1.67 mm, 0.4 mm pitch |

## Appendix B — Post-mortem conclusions

Measured on the failed board:

- D6, D7, D8 (BAT46WS): good.
- C74, C75, C76 (1 µF bootstrap): good.
- The three LMG1210s are damaged internally.

How to confirm an IC is dead (5 V bench supply, no bus):

1. With 5 V on VDD and the low side switching, measure BST–GND and HB–HS. If D6 and C74 are good but BST never rises above ~1 V, the internal bootstrap switch or its ESD diode is open.
2. With EN/HI high and HS tied to GND, measure HO–HS. No output with a good HS connection and a good gate resistor means the high-side output/level shifter is dead.
3. Measure HO–HS and LO–GND resistance with power off. A dead output often reads a few ohms or open; compare the three ICs.
4. A working IC on the same board (if any) gives a reference.

Conclusion: the external bootstrap network survived; the ICs did not. That is consistent with the fault entering through the gate/HS pins when the FET's all-pins short tied the gate to the 58 V rail. The old board is a mechanical reference only.
