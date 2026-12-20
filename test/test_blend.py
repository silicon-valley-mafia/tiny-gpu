"""Graphics kernel: alpha-blend two 16-pixel greyscale rows (fork addition, 2026-12-20).

C[i] = (3*A[i] + 1*B[i]) / 4      i.e. 75 % of image A over 25 % of image B

16 threads = 4 blocks of 4 threads, so both cores are used. Written in assembly and
assembled by test/helpers/asm.py (checked bit-for-bit against the upstream kernels by
test/check_asm.py). The kernel is branch-free, so it is safe on tiny-gpu, which assumes
that all threads of a block stay on the same PC (no divergence support).
"""
import cocotb
from cocotb.triggers import RisingEdge
from .helpers.setup import setup
from .helpers.memory import Memory
from .helpers.format import format_cycle
from .helpers.logger import logger
from .helpers.asm import assemble

KERNEL = """
.threads 16
MUL   R0, %blockIdx, %blockDim
ADD   R0, R0, %threadIdx        ; i = blockIdx * blockDim + threadIdx
CONST R1, #0                    ; base of image A
CONST R2, #16                   ; base of image B
CONST R3, #32                   ; base of output C
CONST R4, #3                    ; weight of A
CONST R5, #4                    ; weight total
ADD   R6, R1, R0
LDR   R6, R6                    ; a = A[i]
ADD   R7, R2, R0
LDR   R7, R7                    ; b = B[i]
MUL   R6, R6, R4                ; 3a
ADD   R6, R6, R7                ; 3a + b   (max 240, fits in 8 bits)
DIV   R6, R6, R5                ; (3a + b) / 4
ADD   R8, R3, R0
STR   R8, R6                    ; C[i] = result
RET
"""

N = 16
A = [4 * i for i in range(N)]          # dark -> light gradient, 0..60
B = [60 - 4 * i for i in range(N)]     # light -> dark gradient, 60..0


@cocotb.test()
async def test_blend(dut):
    program_memory = Memory(dut=dut, addr_bits=8, data_bits=16, channels=1, name="program")
    program = assemble(KERNEL)

    data_memory = Memory(dut=dut, addr_bits=8, data_bits=8, channels=4, name="data")
    data = A + B

    await setup(dut=dut, program_memory=program_memory, program=program,
                data_memory=data_memory, data=data, threads=N)

    data_memory.display(48)

    cycles = 0
    while dut.done.value != 1:
        data_memory.run()
        program_memory.run()
        await cocotb.triggers.ReadOnly()
        format_cycle(dut, cycles)
        await RisingEdge(dut.clk)
        cycles += 1

    logger.info(f"Completed in {cycles} cycles")
    data_memory.display(48)

    expected = [(3 * a + b) // 4 for a, b in zip(A, B)]
    got = [data_memory.memory[32 + i] for i in range(N)]
    logger.info(f"expected {expected}")
    logger.info(f"got      {got}")
    for i, (e, g) in enumerate(zip(expected, got)):
        assert g == e, f"pixel {i}: expected {e}, got {g}"
