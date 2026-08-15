PREFIX ?= mipsel-elf-
CC := $(PREFIX)gcc
LD := $(PREFIX)ld
OBJCOPY := $(PREFIX)objcopy
OBJDUMP := $(PREFIX)objdump
CFLAGS := -march=mips32 -mno-abicalls -fno-pic -G0 -Os -Wall -Wextra \
          -ffreestanding -fno-builtin -fomit-frame-pointer -nostdlib
LDFLAGS := -EL -T linker.ld -Map nand-read.map

.PHONY: all clean
all: nand-read.bin nand-read.dis

nand-read.o: nand-read.c
	$(CC) $(CFLAGS) -c -o $@ $<

nand-read.elf: nand-read.o linker.ld
	$(LD) $(LDFLAGS) -o $@ nand-read.o

nand-read.bin: nand-read.elf
	$(OBJCOPY) -O binary $< $@

nand-read.dis: nand-read.elf
	$(OBJDUMP) -d $< > $@

clean:
	rm -f nand-read.o nand-read.elf nand-read.bin nand-read.map nand-read.dis
