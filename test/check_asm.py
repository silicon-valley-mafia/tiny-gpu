"""Self-check: the assembler must reproduce the hand-encoded upstream kernels bit for bit."""
import ast, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent / "helpers"))
from asm import assemble

MATADD = """
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx
CONST R1, #0
CONST R2, #8
CONST R3, #16
ADD R4, R1, R0
LDR R4, R4
ADD R5, R2, R0
LDR R5, R5
ADD R6, R4, R5
ADD R7, R3, R0
STR R7, R6
RET
"""
MATMUL = """
MUL R0, %blockIdx, %blockDim
ADD R0, R0, %threadIdx
CONST R1, #1
CONST R2, #2
CONST R3, #0
CONST R4, #4
CONST R5, #8
DIV R6, R0, R2
MUL R7, R6, R2
SUB R7, R0, R7
CONST R8, #0
CONST R9, #0
LOOP:
  MUL R10, R6, R2
  ADD R10, R10, R9
  ADD R10, R10, R3
  LDR R10, R10
  MUL R11, R9, R2
  ADD R11, R11, R7
  ADD R11, R11, R4
  LDR R11, R11
  MUL R12, R10, R11
  ADD R8, R8, R12
  ADD R9, R9, R1
  CMP R9, R2
  BRn LOOP
ADD R9, R5, R0
STR R9, R8
RET
"""

def upstream_program(path):
    tree = ast.parse(pathlib.Path(path).read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "program":
            return [ast.literal_eval(e) for e in node.value.elts]
    raise SystemExit(f"no program list in {path}")

here = pathlib.Path(__file__).parent
ok = True
for name, src, f in (("matadd", MATADD, "test_matadd.py"), ("matmul", MATMUL, "test_matmul.py")):
    got, want = assemble(src), upstream_program(here / f)
    same = got == want
    ok &= same
    print(f"{name}: {len(got)} words, {'MATCH' if same else 'MISMATCH'}")
    if not same:
        for i, (g, w) in enumerate(zip(got, want)):
            if g != w: print(f"  word {i}: got {g:016b} want {w:016b}")
sys.exit(0 if ok else 1)
