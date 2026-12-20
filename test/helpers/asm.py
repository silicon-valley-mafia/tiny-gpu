"""Tiny assembler for the tiny-gpu ISA (see README / docs/images/isa.png). Fork addition, 2026-12-20.

Encoding (16-bit):  [15:12] opcode  [11:8] rd  [7:4] rs  [3:0] rt
  CONST rd, #imm      -> [7:0] = imm
  BRnzp label|#addr   -> [11:9] = nzp mask, [7:0] = absolute target
  CMP rs, rt          -> rd field = 0
  LDR rd, rs          -> rt field = 0
  STR rs, rt          -> rd field = 0  (store value rt at address rs)
Registers: R0-R12, %blockIdx = R13, %blockDim = R14, %threadIdx = R15.
Comments start with ';'. Labels end with ':'. Lines starting with '.' (e.g. .threads) are ignored.
"""
import re

OPC = {"NOP": 0b0000, "BR": 0b0001, "CMP": 0b0010, "ADD": 0b0011, "SUB": 0b0100,
       "MUL": 0b0101, "DIV": 0b0110, "LDR": 0b0111, "STR": 0b1000, "CONST": 0b1001,
       "RET": 0b1111}
SPECIAL = {"%blockidx": 13, "%blockdim": 14, "%threadidx": 15}


def _reg(tok):
    t = tok.strip().lower()
    if t in SPECIAL:
        return SPECIAL[t]
    m = re.fullmatch(r"r(\d+)", t)
    if not m or not 0 <= int(m.group(1)) <= 15:
        raise ValueError(f"bad register {tok!r}")
    return int(m.group(1))


def _imm(tok, labels=None):
    t = tok.strip()
    if labels is not None and t in labels:
        return labels[t]
    v = int(t.lstrip("#"), 0)
    if not 0 <= v <= 255:
        raise ValueError(f"immediate out of range: {tok!r}")
    return v


def assemble(src):
    """Return a list of 16-bit instruction words for the assembly text `src`."""
    lines, labels = [], {}
    for raw in src.splitlines():
        line = raw.split(";", 1)[0].strip()
        if not line or line.startswith("."):
            continue
        while ":" in line:
            lab, line = line.split(":", 1)
            labels[lab.strip()] = len(lines)
            line = line.strip()
        if line:
            lines.append(line)
    words = []
    for line in lines:
        op, _, rest = line.partition(" ")
        args = [a for a in (x.strip() for x in rest.split(",")) if a]
        up = op.upper()
        if up.startswith("BR"):
            flags = up[2:] or "NZP"
            nzp = (4 if "N" in flags else 0) | (2 if "Z" in flags else 0) | (1 if "P" in flags else 0)
            words.append((OPC["BR"] << 12) | (nzp << 9) | _imm(args[0], labels))
        elif up in ("ADD", "SUB", "MUL", "DIV"):
            rd, rs, rt = map(_reg, args)
            words.append((OPC[up] << 12) | (rd << 8) | (rs << 4) | rt)
        elif up == "CMP":
            rs, rt = map(_reg, args)
            words.append((OPC[up] << 12) | (rs << 4) | rt)
        elif up == "LDR":
            rd, rs = map(_reg, args)
            words.append((OPC[up] << 12) | (rd << 8) | (rs << 4))
        elif up == "STR":
            rs, rt = map(_reg, args)
            words.append((OPC[up] << 12) | (rs << 4) | rt)
        elif up == "CONST":
            words.append((OPC[up] << 12) | (_reg(args[0]) << 8) | _imm(args[1]))
        elif up in ("RET", "NOP"):
            words.append(OPC[up] << 12)
        else:
            raise ValueError(f"unknown instruction {line!r}")
    return words
