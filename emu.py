import sys
import struct

# Purely vibe-coded RV64IMA emulator in Python
# Seems to work okay?

class RV64Emulator:
    def __init__(self, binary_data):
        # Initialize 2MB of memory
        self.MEM_SIZE = 2 * 1024 * 1024
        self.memory = bytearray(self.MEM_SIZE)
        
        # Load binary into memory at offset 0
        # The prompt specifies the input is a flat binary
        length = min(len(binary_data), self.MEM_SIZE)
        self.memory[0:length] = binary_data[:length]

        # Read the starting PC from the first 4 bytes (Little Endian)
        self.pc = struct.unpack("<I", self.memory[0:4])[0]

        # Registers x0-x31 (64-bit integers)
        self.regs = [0] * 32
        
        # Initialize Stack Pointer (x2) to the end of memory
        self.regs[2] = self.MEM_SIZE - 0x100

        self.running = True

    def get_reg(self, r):
        if r == 0: return 0
        return self.regs[r]

    def set_reg(self, r, val):
        if r == 0: return
        # Enforce 64-bit width unsigned
        self.regs[r] = val & 0xFFFFFFFFFFFFFFFF

    def to_signed(self, val):
        """Convert unsigned 64-bit int to signed python int"""
        if val >= 0x8000000000000000:
            return val - 0x10000000000000000
        return val

    def sign_extend(self, val, bits):
        """Sign extend a value of 'bits' width to 64-bit"""
        sign_bit = 1 << (bits - 1)
        return (val & (sign_bit - 1)) - (val & sign_bit)

    def sign_extend_32(self, val):
        """Sign extend a 32-bit value to 64-bit"""
        val = val & 0xFFFFFFFF
        if val & 0x80000000:
            return val | 0xFFFFFFFF00000000
        return val

    def mulh_signed(self, a, b):
        """Signed 64x64 -> 128-bit multiply, return upper 64 bits"""
        # Convert to signed Python ints
        a_signed = self.to_signed(a)
        b_signed = self.to_signed(b)
        # Python handles arbitrary precision
        result = a_signed * b_signed
        # Extract upper 64 bits
        return (result >> 64) & 0xFFFFFFFFFFFFFFFF

    def mulh_unsigned(self, a, b):
        """Unsigned 64x64 -> 128-bit multiply, return upper 64 bits"""
        result = a * b
        return (result >> 64) & 0xFFFFFFFFFFFFFFFF

    def mulhsu(self, a, b):
        """Signed×unsigned 64x64 -> 128-bit multiply, return upper 64 bits"""
        a_signed = self.to_signed(a)
        # b is unsigned
        result = a_signed * b
        # Extract upper 64 bits
        return (result >> 64) & 0xFFFFFFFFFFFFFFFF

    def mem_read(self, addr, size):
        if addr < 0 or addr + size > self.MEM_SIZE:
            raise Exception(f"Memory Access Violation: {hex(addr)}")
        return int.from_bytes(self.memory[addr:addr+size], 'little')

    def mem_write(self, addr, size, val):
        if addr < 0 or addr + size > self.MEM_SIZE:
            raise Exception(f"Memory Access Violation: {hex(addr)}")
        # Mask value to size
        data = (val & ((1 << (size * 8)) - 1)).to_bytes(size, 'little')
        self.memory[addr:addr+size] = data

    def step(self):
        # Fetch
        inst = self.mem_read(self.pc, 4)
        current_pc = self.pc
        self.pc += 4

        # Decode
        opcode = inst & 0x7F
        rd = (inst >> 7) & 0x1F
        funct3 = (inst >> 12) & 0x7
        rs1 = (inst >> 15) & 0x1F
        rs2 = (inst >> 20) & 0x1F
        funct7 = (inst >> 25) & 0x7F

        # Immediate decoding
        i_imm = self.sign_extend((inst >> 20), 12)
        s_imm = self.sign_extend(((inst >> 25) << 5) | ((inst >> 7) & 0x1F), 12)
        b_imm = self.sign_extend(
            ((inst >> 31) << 12) | (((inst >> 7) & 1) << 11) | 
            (((inst >> 25) & 0x3F) << 5) | (((inst >> 8) & 0xF) << 1), 13
        )
        j_imm = self.sign_extend(
            ((inst >> 31) << 20) | (((inst >> 12) & 0xFF) << 12) |
            (((inst >> 20) & 1) << 11) | (((inst >> 21) & 0x3FF) << 1), 21
        )
        u_imm = inst & 0xFFFFF000

        # Execute

        # --- LUI (0x37) ---
        if opcode == 0x37:
            self.set_reg(rd, u_imm)

        # --- AUIPC (0x17) ---
        elif opcode == 0x17:
            self.set_reg(rd, current_pc + u_imm)

        # --- JALR (0x67) ---
        elif opcode == 0x67:
            target = (self.get_reg(rs1) + i_imm) & ~1
            self.set_reg(rd, current_pc + 4)
            self.pc = target

        # --- OP-IMM (0x13) ---
        elif opcode == 0x13:
            val_rs1 = self.get_reg(rs1)
            shamt = (inst >> 20) & 0x3F  # 6-bit shift amount for RV64
            if funct3 == 0:   # ADDI
                self.set_reg(rd, val_rs1 + i_imm)
            elif funct3 == 1: # SLLI
                self.set_reg(rd, val_rs1 << shamt)
            elif funct3 == 2: # SLTI
                # Signed comparison
                self.set_reg(rd, 1 if self.to_signed(val_rs1) < i_imm else 0)
            elif funct3 == 3: # SLTIU
                # Unsigned comparison
                self.set_reg(rd, 1 if val_rs1 < (i_imm & 0xFFFFFFFFFFFFFFFF) else 0)
            elif funct3 == 4: # XORI
                self.set_reg(rd, val_rs1 ^ (i_imm & 0xFFFFFFFFFFFFFFFF))
            elif funct3 == 5: # SRLI / SRAI
                if (inst >> 30) & 1:  # SRAI
                    # Arithmetic right shift (sign-extending)
                    val_signed = self.to_signed(val_rs1)
                    result = val_signed >> shamt
                    self.set_reg(rd, result & 0xFFFFFFFFFFFFFFFF)
                else:  # SRLI
                    self.set_reg(rd, val_rs1 >> shamt)
            elif funct3 == 6: # ORI
                self.set_reg(rd, val_rs1 | (i_imm & 0xFFFFFFFFFFFFFFFF))
            elif funct3 == 7: # ANDI
                self.set_reg(rd, val_rs1 & (i_imm & 0xFFFFFFFFFFFFFFFF))
            else:
                raise NotImplementedError(f"Op-Imm funct3 {funct3} not impl")

        # --- OP (0x33) ---
        elif opcode == 0x33:
            val_rs1 = self.get_reg(rs1)
            val_rs2 = self.get_reg(rs2)
            shamt = val_rs2 & 0x3F  # Only lower 6 bits for RV64

            # M Extension: Multiply/Divide (funct7 = 0x01)
            if funct7 == 0x01:
                if funct3 == 0:   # MUL
                    self.set_reg(rd, (val_rs1 * val_rs2) & 0xFFFFFFFFFFFFFFFF)
                elif funct3 == 1: # MULH
                    self.set_reg(rd, self.mulh_signed(val_rs1, val_rs2))
                elif funct3 == 2: # MULHSU
                    self.set_reg(rd, self.mulhsu(val_rs1, val_rs2))
                elif funct3 == 3: # MULHU
                    self.set_reg(rd, self.mulh_unsigned(val_rs1, val_rs2))
                elif funct3 == 4: # DIV
                    if val_rs2 == 0:
                        self.set_reg(rd, 0xFFFFFFFFFFFFFFFF)  # -1
                    elif val_rs1 == 0x8000000000000000 and val_rs2 == 0xFFFFFFFFFFFFFFFF:
                        # Overflow case
                        self.set_reg(rd, 0x8000000000000000)
                    else:
                        result = self.to_signed(val_rs1) // self.to_signed(val_rs2)
                        self.set_reg(rd, result & 0xFFFFFFFFFFFFFFFF)
                elif funct3 == 5: # DIVU
                    if val_rs2 == 0:
                        self.set_reg(rd, 0xFFFFFFFFFFFFFFFF)  # -1
                    else:
                        self.set_reg(rd, val_rs1 // val_rs2)
                elif funct3 == 6: # REM
                    if val_rs2 == 0:
                        self.set_reg(rd, val_rs1)
                    elif val_rs1 == 0x8000000000000000 and val_rs2 == 0xFFFFFFFFFFFFFFFF:
                        # Overflow case
                        self.set_reg(rd, 0)
                    else:
                        result = self.to_signed(val_rs1) % self.to_signed(val_rs2)
                        self.set_reg(rd, result & 0xFFFFFFFFFFFFFFFF)
                elif funct3 == 7: # REMU
                    if val_rs2 == 0:
                        self.set_reg(rd, val_rs1)
                    else:
                        self.set_reg(rd, val_rs1 % val_rs2)
            # Base Integer Instructions
            elif funct3 == 0:
                if funct7 == 0:   # ADD
                    self.set_reg(rd, val_rs1 + val_rs2)
                elif funct7 == 0x20: # SUB
                    self.set_reg(rd, val_rs1 - val_rs2)
            elif funct3 == 1 and funct7 == 0: # SLL
                self.set_reg(rd, val_rs1 << shamt)
            elif funct3 == 2 and funct7 == 0: # SLT
                self.set_reg(rd, 1 if self.to_signed(val_rs1) < self.to_signed(val_rs2) else 0)
            elif funct3 == 3 and funct7 == 0: # SLTU
                self.set_reg(rd, 1 if val_rs1 < val_rs2 else 0)
            elif funct3 == 4 and funct7 == 0: # XOR
                self.set_reg(rd, val_rs1 ^ val_rs2)
            elif funct3 == 5:
                if funct7 == 0:   # SRL
                    self.set_reg(rd, val_rs1 >> shamt)
                elif funct7 == 0x20: # SRA
                    val_signed = self.to_signed(val_rs1)
                    result = val_signed >> shamt
                    self.set_reg(rd, result & 0xFFFFFFFFFFFFFFFF)
            elif funct3 == 6 and funct7 == 0: # OR
                self.set_reg(rd, val_rs1 | val_rs2)
            elif funct3 == 7 and funct7 == 0: # AND
                self.set_reg(rd, val_rs1 & val_rs2)
            else:
                raise NotImplementedError(f"Op funct3={funct3} funct7={funct7} not impl")

        # --- STORE (0x23) ---
        elif opcode == 0x23:
            base = self.get_reg(rs1)
            val = self.get_reg(rs2)
            addr = base + s_imm
            if funct3 == 0:   # SB
                self.mem_write(addr, 1, val)
            elif funct3 == 1: # SH
                self.mem_write(addr, 2, val)
            elif funct3 == 2: # SW
                self.mem_write(addr, 4, val)
            elif funct3 == 3: # SD
                self.mem_write(addr, 8, val)
            else:
                raise NotImplementedError(f"Store funct3 {funct3} not impl")

        # --- LOAD (0x03) ---
        elif opcode == 0x03:
            base = self.get_reg(rs1)
            addr = base + i_imm
            if funct3 == 0:   # LB
                val = self.mem_read(addr, 1)
                self.set_reg(rd, self.sign_extend(val, 8))
            elif funct3 == 1: # LH
                val = self.mem_read(addr, 2)
                self.set_reg(rd, self.sign_extend(val, 16))
            elif funct3 == 2: # LW
                val = self.mem_read(addr, 4)
                self.set_reg(rd, self.sign_extend(val, 32))
            elif funct3 == 3: # LD
                self.set_reg(rd, self.mem_read(addr, 8))
            elif funct3 == 4: # LBU
                self.set_reg(rd, self.mem_read(addr, 1))
            elif funct3 == 5: # LHU
                self.set_reg(rd, self.mem_read(addr, 2))
            elif funct3 == 6: # LWU
                self.set_reg(rd, self.mem_read(addr, 4))
            else:
                raise NotImplementedError(f"Load funct3 {funct3} not impl")

        # --- BRANCH (0x63) ---
        elif opcode == 0x63:
            val_rs1 = self.get_reg(rs1)
            val_rs2 = self.get_reg(rs2)
            take = False

            if funct3 == 0:   # BEQ
                take = (val_rs1 == val_rs2)
            elif funct3 == 1: # BNE
                take = (val_rs1 != val_rs2)
            elif funct3 == 4: # BLT
                take = (self.to_signed(val_rs1) < self.to_signed(val_rs2))
            elif funct3 == 5: # BGE
                take = (self.to_signed(val_rs1) >= self.to_signed(val_rs2))
            elif funct3 == 6: # BLTU
                take = (val_rs1 < val_rs2)
            elif funct3 == 7: # BGEU
                take = (val_rs1 >= val_rs2)
            else:
                raise NotImplementedError(f"Branch funct3 {funct3} not impl")

            if take:
                # PC is already advanced by 4, adjust relative to original PC
                self.pc = current_pc + b_imm

        # --- FENCE (0x0F) ---
        elif opcode == 0x0F:
            # FENCE and FENCE.I are NOPs in single-threaded emulator
            pass

        # --- JAL (0x6F) ---
        elif opcode == 0x6f:
            self.set_reg(rd, current_pc + 4)
            self.pc = current_pc + j_imm

        # --- SYSTEM (0x73) ---
        elif opcode == 0x73:
            if i_imm == 1:  # EBREAK
                # Raise exception or halt
                raise Exception(f"EBREAK at {hex(current_pc)}")

            # ECALL (i_imm == 0)
            a7 = self.get_reg(17) # Syscall number
            a0 = self.get_reg(10) # Arg 0
            a1 = self.get_reg(11) # Arg 1
            a2 = self.get_reg(12) # Arg 2

            if a7 == 64: # sys_write (fd, buf, count)
                # Read string from memory
                try:
                    data = self.memory[a1:a1+a2]
                    # We assume ASCII/UTF-8 output
                    sys.stdout.buffer.write(data)
                    sys.stdout.flush()
                    self.set_reg(10, a2) # Return count
                except Exception as e:
                    self.set_reg(10, -1)
            
            elif a7 == 63: # sys_read (fd, buf, count)
                # Simple implementation: read from stdin
                # Note: The assembly reads 1 byte at a time
                try:
                    data = sys.stdin.buffer.read(a2)
                    if not data:
                        # EOF case: Assembly expects -1 (0xFF..FF)
                        self.set_reg(10, -1) 
                    else:
                        for i, b in enumerate(data):
                            self.memory[a1+i] = b
                        self.set_reg(10, len(data))
                except:
                    self.set_reg(10, -1)

            elif a7 == 93: # sys_exit (code)
                self.running = False
                # Optional: print exit code
                # print(f"\nExited with code {a0}")

            else:
                print(f"Unknown syscall {a7}")

        # --- AMO (0x2F) - Atomic Memory Operations (A Extension) ---
        elif opcode == 0x2F:
            funct5 = (inst >> 27) & 0x1F
            addr = self.get_reg(rs1)
            val_rs2 = self.get_reg(rs2)

            if funct3 == 2:  # Word operations (32-bit)
                size = 4
                if funct5 == 0x02:  # LR.W
                    val = self.mem_read(addr, size)
                    self.set_reg(rd, self.sign_extend_32(val))
                elif funct5 == 0x03:  # SC.W
                    # Store conditional: always succeed in single-threaded
                    self.mem_write(addr, size, val_rs2)
                    self.set_reg(rd, 0)  # Success
                else:
                    # AMO operations
                    old_val = self.mem_read(addr, size)
                    old_val_32 = old_val & 0xFFFFFFFF
                    new_val_32 = val_rs2 & 0xFFFFFFFF

                    if funct5 == 0x01:    # AMOSWAP.W
                        result = new_val_32
                    elif funct5 == 0x00:  # AMOADD.W
                        result = (old_val_32 + new_val_32) & 0xFFFFFFFF
                    elif funct5 == 0x04:  # AMOXOR.W
                        result = old_val_32 ^ new_val_32
                    elif funct5 == 0x0C:  # AMOAND.W
                        result = old_val_32 & new_val_32
                    elif funct5 == 0x08:  # AMOOR.W
                        result = old_val_32 | new_val_32
                    elif funct5 == 0x10:  # AMOMIN.W
                        old_signed = self.sign_extend_32(old_val_32)
                        new_signed = self.sign_extend_32(new_val_32)
                        result = old_val_32 if old_signed < new_signed else new_val_32
                    elif funct5 == 0x14:  # AMOMAX.W
                        old_signed = self.sign_extend_32(old_val_32)
                        new_signed = self.sign_extend_32(new_val_32)
                        result = old_val_32 if old_signed > new_signed else new_val_32
                    elif funct5 == 0x18:  # AMOMINU.W
                        result = old_val_32 if old_val_32 < new_val_32 else new_val_32
                    elif funct5 == 0x1C:  # AMOMAXU.W
                        result = old_val_32 if old_val_32 > new_val_32 else new_val_32
                    else:
                        raise NotImplementedError(f"AMO.W funct5 {funct5} not impl")

                    self.mem_write(addr, size, result)
                    self.set_reg(rd, self.sign_extend_32(old_val_32))

            elif funct3 == 3:  # Doubleword operations (64-bit)
                size = 8
                if funct5 == 0x02:  # LR.D
                    val = self.mem_read(addr, size)
                    self.set_reg(rd, val)
                elif funct5 == 0x03:  # SC.D
                    # Store conditional: always succeed in single-threaded
                    self.mem_write(addr, size, val_rs2)
                    self.set_reg(rd, 0)  # Success
                else:
                    # AMO operations
                    old_val = self.mem_read(addr, size)

                    if funct5 == 0x01:    # AMOSWAP.D
                        result = val_rs2
                    elif funct5 == 0x00:  # AMOADD.D
                        result = (old_val + val_rs2) & 0xFFFFFFFFFFFFFFFF
                    elif funct5 == 0x04:  # AMOXOR.D
                        result = old_val ^ val_rs2
                    elif funct5 == 0x0C:  # AMOAND.D
                        result = old_val & val_rs2
                    elif funct5 == 0x08:  # AMOOR.D
                        result = old_val | val_rs2
                    elif funct5 == 0x10:  # AMOMIN.D
                        old_signed = self.to_signed(old_val)
                        new_signed = self.to_signed(val_rs2)
                        result = old_val if old_signed < new_signed else val_rs2
                    elif funct5 == 0x14:  # AMOMAX.D
                        old_signed = self.to_signed(old_val)
                        new_signed = self.to_signed(val_rs2)
                        result = old_val if old_signed > new_signed else val_rs2
                    elif funct5 == 0x18:  # AMOMINU.D
                        result = old_val if old_val < val_rs2 else val_rs2
                    elif funct5 == 0x1C:  # AMOMAXU.D
                        result = old_val if old_val > val_rs2 else val_rs2
                    else:
                        raise NotImplementedError(f"AMO.D funct5 {funct5} not impl")

                    self.mem_write(addr, size, result)
                    self.set_reg(rd, old_val)
            else:
                raise NotImplementedError(f"AMO funct3 {funct3} not impl")

        # --- OP-IMM-32 (0x1B) - RV64I 32-bit immediate operations ---
        elif opcode == 0x1B:
            val_rs1 = self.get_reg(rs1) & 0xFFFFFFFF  # Take lower 32 bits
            shamt = (inst >> 20) & 0x1F  # 5-bit shift amount for 32-bit ops
            if funct3 == 0:   # ADDIW
                result = (val_rs1 + (i_imm & 0xFFFFFFFF)) & 0xFFFFFFFF
                self.set_reg(rd, self.sign_extend_32(result))
            elif funct3 == 1: # SLLIW
                result = (val_rs1 << shamt) & 0xFFFFFFFF
                self.set_reg(rd, self.sign_extend_32(result))
            elif funct3 == 5: # SRLIW / SRAIW
                if (inst >> 30) & 1:  # SRAIW
                    # Arithmetic right shift on 32-bit value
                    val_signed = self.sign_extend_32(val_rs1)
                    result = (val_signed >> shamt) & 0xFFFFFFFF
                    self.set_reg(rd, self.sign_extend_32(result))
                else:  # SRLIW
                    result = (val_rs1 >> shamt) & 0xFFFFFFFF
                    self.set_reg(rd, self.sign_extend_32(result))
            else:
                raise NotImplementedError(f"OP-IMM-32 funct3 {funct3} not impl")

        # --- OP-32 (0x3B) - RV64I 32-bit register operations ---
        elif opcode == 0x3B:
            val_rs1 = self.get_reg(rs1) & 0xFFFFFFFF
            val_rs2 = self.get_reg(rs2) & 0xFFFFFFFF
            shamt = val_rs2 & 0x1F  # Only lower 5 bits for 32-bit shifts

            # M Extension: 32-bit Multiply/Divide (funct7 = 0x01)
            if funct7 == 0x01:
                if funct3 == 0:   # MULW
                    result = (val_rs1 * val_rs2) & 0xFFFFFFFF
                    self.set_reg(rd, self.sign_extend_32(result))
                elif funct3 == 4: # DIVW
                    if val_rs2 == 0:
                        self.set_reg(rd, 0xFFFFFFFFFFFFFFFF)  # -1
                    elif val_rs1 == 0x80000000 and val_rs2 == 0xFFFFFFFF:
                        # Overflow case
                        self.set_reg(rd, self.sign_extend_32(0x80000000))
                    else:
                        val1_signed = self.sign_extend_32(val_rs1)
                        val2_signed = self.sign_extend_32(val_rs2)
                        result = (val1_signed // val2_signed) & 0xFFFFFFFF
                        self.set_reg(rd, self.sign_extend_32(result))
                elif funct3 == 5: # DIVUW
                    if val_rs2 == 0:
                        self.set_reg(rd, 0xFFFFFFFFFFFFFFFF)  # -1
                    else:
                        result = (val_rs1 // val_rs2) & 0xFFFFFFFF
                        self.set_reg(rd, self.sign_extend_32(result))
                elif funct3 == 6: # REMW
                    if val_rs2 == 0:
                        self.set_reg(rd, self.sign_extend_32(val_rs1))
                    elif val_rs1 == 0x80000000 and val_rs2 == 0xFFFFFFFF:
                        # Overflow case
                        self.set_reg(rd, 0)
                    else:
                        val1_signed = self.sign_extend_32(val_rs1)
                        val2_signed = self.sign_extend_32(val_rs2)
                        result = (val1_signed % val2_signed) & 0xFFFFFFFF
                        self.set_reg(rd, self.sign_extend_32(result))
                elif funct3 == 7: # REMUW
                    if val_rs2 == 0:
                        self.set_reg(rd, self.sign_extend_32(val_rs1))
                    else:
                        result = (val_rs1 % val_rs2) & 0xFFFFFFFF
                        self.set_reg(rd, self.sign_extend_32(result))
            # Base Integer 32-bit Instructions
            elif funct3 == 0:
                if funct7 == 0:   # ADDW
                    result = (val_rs1 + val_rs2) & 0xFFFFFFFF
                    self.set_reg(rd, self.sign_extend_32(result))
                elif funct7 == 0x20: # SUBW
                    result = (val_rs1 - val_rs2) & 0xFFFFFFFF
                    self.set_reg(rd, self.sign_extend_32(result))
            elif funct3 == 1 and funct7 == 0: # SLLW
                result = (val_rs1 << shamt) & 0xFFFFFFFF
                self.set_reg(rd, self.sign_extend_32(result))
            elif funct3 == 5:
                if funct7 == 0:   # SRLW
                    result = (val_rs1 >> shamt) & 0xFFFFFFFF
                    self.set_reg(rd, self.sign_extend_32(result))
                elif funct7 == 0x20: # SRAW
                    val_signed = self.sign_extend_32(val_rs1)
                    result = (val_signed >> shamt) & 0xFFFFFFFF
                    self.set_reg(rd, self.sign_extend_32(result))
            else:
                raise NotImplementedError(f"OP-32 funct3={funct3} funct7={funct7} not impl")

        else:
            raise NotImplementedError(f"Unknown Opcode {hex(opcode)} at {hex(current_pc)}")

    def run(self):
        while self.running:
            self.step()

# --- Usage Example ---
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python rv64_emu.py <binary_file>")
    else:
        with open(sys.argv[1], "rb") as f:
            data = f.read()
        
        cpu = RV64Emulator(data)
        cpu.run()