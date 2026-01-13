import sys
import struct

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

        # Execute
        
        # --- OP-IMM (0x13) ---
        if opcode == 0x13:
            val_rs1 = self.get_reg(rs1)
            if funct3 == 0:   # ADDI
                self.set_reg(rd, val_rs1 + i_imm)
            elif funct3 == 3: # SLTIU (Used for SEQZ)
                # Unsigned comparison
                self.set_reg(rd, 1 if val_rs1 < (i_imm & 0xFFFFFFFFFFFFFFFF) else 0)
            else:
                raise NotImplementedError(f"Op-Imm funct3 {funct3} not impl")

        # --- OP (0x33) ---
        elif opcode == 0x33:
            val_rs1 = self.get_reg(rs1)
            val_rs2 = self.get_reg(rs2)
            if funct3 == 0 and funct7 == 0: # ADD
                self.set_reg(rd, val_rs1 + val_rs2)
            elif funct3 == 6 and funct7 == 0: # OR
                self.set_reg(rd, val_rs1 | val_rs2)
            else:
                raise NotImplementedError(f"Op funct3 {funct3} not impl")

        # --- STORE (0x23) ---
        elif opcode == 0x23:
            base = self.get_reg(rs1)
            val = self.get_reg(rs2)
            addr = base + s_imm
            if funct3 == 0:   # SB
                self.mem_write(addr, 1, val)
            elif funct3 == 3: # SD
                self.mem_write(addr, 8, val)
            else:
                raise NotImplementedError(f"Store funct3 {funct3} not impl")

        # --- LOAD (0x03) ---
        elif opcode == 0x03:
            base = self.get_reg(rs1)
            addr = base + i_imm
            if funct3 == 4:   # LBU
                self.set_reg(rd, self.mem_read(addr, 1))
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
            elif funct3 == 6: # BLTU
                take = (val_rs1 < val_rs2)
            else:
                raise NotImplementedError(f"Branch funct3 {funct3} not impl")
            
            if take:
                # PC is already advanced by 4, adjust relative to original PC
                self.pc = current_pc + b_imm

        # --- JAL (0x6F) ---
        elif opcode == 0x6f:
            self.set_reg(rd, current_pc + 4)
            self.pc = current_pc + j_imm

        # --- SYSTEM (0x73) ---
        elif opcode == 0x73:
            # ECALL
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