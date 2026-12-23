# SPDX-License-Identifier: GPL-3.0-only
"""Re-export both KiCad designs and check Rev A interface and purchasing invariants."""
import csv
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

SRC = Path(__file__).resolve().parents[1] / "hardware"
CLI = os.environ.get("KICAD_CLI", "kicad-cli")


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def export(board, dest):
    source = SRC / (board + ".kicad_sch")
    xml = dest / (board + ".xml")
    subprocess.run([CLI, "sch", "erc", "--exit-code-violations",
                    "-o", dest / (board + ".rpt"), source], check=True)
    subprocess.run([CLI, "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", xml, source], check=True)
    data = ET.parse(xml)
    parts = {}
    for part in data.findall("components/comp"):
        ref = part.get("ref")
        if not ref.startswith("TP"):
            parts[ref] = (part.findtext("fields/field[@name='MPN']"),
                          part.findtext("footprint") or "")
    nets = {}
    for net in data.findall("nets/net"):
        name = net.get("name").lstrip("/")
        for pin in net:
            key = pin.get("ref"), pin.get("pin")
            require(key not in nets, f"{board} duplicate {key}")
            nets[key] = None if "no_connect" in pin.get("pintype") else name
    print(f"{board}: {len(parts)} fitted parts and {len(nets)} pins")
    return parts, nets


def check_port(hub, desk):
    def pins(board, ref, pairs):
        for num, name in pairs:
            key = ref, str(num)
            require(key in board and board[key] == name,
                    f"{ref}.{num}: expected {name}, got {board.get(key)}")

    pins(desk, "J1", enumerate(["C_GND"] + [None]*10 + ["C_GND"], 1))
    pins(desk, "J1", [("A", "C_GND"), ("B", "FLAG2"), ("N", "C_GND")])
    pins(desk, "U5", [(6, "DRIVE"), (7, "PG"), (11, "SYNC"), (10, "H_3V3")])
    pins(desk, "U6", [(1, "PG"), (4, None), (5, "C_3V0")])
    pins(desk, "U7", [(1, "VIN"), (2, "C_GND"), (3, "VIN"), (5, "C_3V0")])
    pins(desk, "D7", [(1, "VIN"), (2, "FUSED")])
    pins(desk, "Q1", [(1, "GATE"), (2, "C_GND"), (3, "SINK")])
    for ref, pair in {"R29": ("DRIVE", "GATE"), "R30": ("GATE", "C_GND"),
                      "R31": ("SINK", "LIMIT"), "JP1": ("LIMIT", "FLAG2")}.items():
        pins(desk, ref, enumerate(pair, 1))
    require({k for k, v in desk.items() if v == "FLAG2"} ==
            {("J1", "B"), ("D6", "6"), ("JP1", "2"), ("TP2", "1")},
            "Unexpected connection or bias on FLAG2")
    for ref in ("U4", "U5"):
        pins(desk, ref, [(1, "C_3V0"), (8, "C_GND"), (9, "H_GND"), (16, "H_3V3")])
    for i, letter in enumerate("CDEFHJKLM"):
        c = f"PB{i}" if i < 8 else "PA2"
        local = str(i) if i < 8 else "_STB"
        sig = f"D{i}" if i < 8 else "STB"
        pins(desk, "J1", [(letter, c)])
        pins(desk, f"D{4+i//4}", [((1, 6, 3, 4)[i%4], c), (2, "C_GND")])
        pins(desk, f"R{1+2*i}", [(1, c), (2, "IN"+local)])
        pins(desk, f"R{2+2*i}", [(1, "IN"+local), (2, "C_GND")])
        pins(desk, f"U{1+i//3}", [((1, 3, 6)[i%3], "IN"+local),
                                   ((7, 5, 2)[i%3], "B"+local)])
        pins(desk, "U4" if i < 6 else "U5",
             [(2+i if i < 6 else i-3, "B"+local), (15-i if i < 6 else 20-i, "Y"+local)])
        pins(desk, f"R{19+i}", [(1, "Y"+local), (2, sig)])
        pins(desk, "J2", [(2*i+1, sig), (2*i+2, "H_GND")])
        pico = [1, 2, 4, 5, 6, 7, 9, 10, 11, 12, 14, 15, 16, 17, 19, 20, 21, 22]
        for j, prefix in enumerate(("A_", "B_")):
            rx = prefix + (f"RX{i}" if i < 8 else "EDGE")
            pins(hub, f"J{j+1}", [(2*i+1, prefix+sig), (2*i+2, "H_GND")])
            pins(hub, f"R{2+10*j+i}", [(1, prefix+sig), (2, rx)])
            pins(hub, "A1", [(pico[9*j+i], rx)])
    pins(desk, "J2", [(19, "SYNC"), (20, "H_3V3")])
    pins(hub, "A1", [(24, "TICK"), (25, "ENABLE"), (36, "H_3V3")])
    pins(hub, "JP1", [(1, "ENABLE"), (2, "ARM")])
    pins(hub, "U1", [(1, "TICK"), (2, "ARM"), (4, "GO")])
    for j, prefix in enumerate(("A_", "B_")):
        pins(hub, f"R{1+10*j}", [(1, "GO"), (2, prefix+"SYNC")])
        pins(hub, f"J{j+1}", [(19, prefix+"SYNC"), (20, prefix+"3V3")])


def check_bom(hub, desk):
    with (SRC / "C320-RevA-BOM.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            for parts, field, qty in [(hub, "Hub refs", "Hub qty"),
                                      (desk, "Desk refs (per board)", "Qty per desk")]:
                refs = row[field].split()
                require(len(refs) == int(row[qty]), f"Incorrect quantity {refs}")
                for ref in refs:
                    require(parts.pop(ref, None) == (row["MPN or specification"], row["Footprint"]),
                            f"{field} mismatch at {ref}")
            n = int(row["Hub qty"]) + 2*int(row["Qty per desk"]) + int(row["Kit extras"])
            require(n == int(row["Total for 1 hub + 2 desks"]), f"Wrong total {row}")
    require(not hub and not desk, f"Missing BOM entries {hub} {desk}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        a, h = export("Hub", Path(temp))
        b, d = export("Desk", Path(temp))
        check_port(h, d)
        check_bom(a, b)
        print("Rev A port mapping and BOM checks passed")
