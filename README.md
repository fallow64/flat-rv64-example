> [!CAUTION]
> Work in progress!

## flat-rv64-example

A template to compile C to a flat RISC-V RV64IMA binary.

Fair warning, you may need to check your GCC/LLVM paths and you may have to modify the Makefile to suit your system.

### Binary Layout

The binary is laid out as follows:

- Bytes `0x00` - `0x03`: Initial PC
- Code Section
- Read-Only Data Section
- BSS Section

The output binary then can be ran by any simple RISC-V RV64IMA emulator or simulator (such as in DiamondFire).
