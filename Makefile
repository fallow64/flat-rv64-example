TARGET := riscv64-unknown-elf
ARCH := rv64ima
ABI := lp64

# Toolchain
CC      ?= clang
OBJCOPY ?= llvm-objcopy
CFLAGS  += -O2 -Wall -Wextra -ffreestanding -nostdlib -fno-builtin
LDFLAGS += -fuse-ld=lld -Wl,-T,linker_script.ld -nostdlib

# Add target-specific flags
CFLAGS  += --target=$(TARGET) -march=$(ARCH) -mabi=$(ABI)
LDFLAGS += --target=$(TARGET) -march=$(ARCH) -mabi=$(ABI)

# Directories
SRC_DIR   := src
BUILD_DIR := build

# Files - find all .c files recursively
SRCS   := $(shell find $(SRC_DIR) -name '*.c')
OBJS   := $(SRCS:$(SRC_DIR)/%.c=$(BUILD_DIR)/%.o)
ELF    := $(BUILD_DIR)/app.elf
BIN    := $(BUILD_DIR)/app.bin

# Default target
all: $(BIN)

# Link ELF
$(ELF): $(OBJS) | $(BUILD_DIR)
	$(CC) $(LDFLAGS) $^ -o $@

# Convert ELF → flat binary
$(BIN): $(ELF)
	$(OBJCOPY) -O binary $< $@

# Compile objects
$(BUILD_DIR)/%.o: $(SRC_DIR)/%.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

# Ensure build directory exists
$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

# Cleanup
clean:
	rm -rf $(BUILD_DIR)

.PHONY: all clean
