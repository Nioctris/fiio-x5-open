PREFIX ?= mipsel-linux-gnu-
CC := $(PREFIX)gcc
LD := $(PREFIX)ld
OBJCOPY := $(PREFIX)objcopy
OBJDUMP := $(PREFIX)objdump

CFLAGS := -march=mips32 -mno-abicalls -fno-pic -G0 -Os -Wall -Wextra \
          -ffreestanding -fno-builtin -fomit-frame-pointer -nostdlib
LDFLAGS := -EL -T linker.ld -Map smoke.map

.PHONY: all clean

all: smoke.bin smoke.dis

smoke.o: smoke.c
	$(CC) $(CFLAGS) -c -o $@ $<

smoke.elf: smoke.o linker.ld
	$(LD) $(LDFLAGS) -o $@ smoke.o

smoke.bin: smoke.elf
	$(OBJCOPY) -O binary $< $@

smoke.dis: smoke.elf
	$(OBJDUMP) -d $< > $@

clean:
	rm -f smoke.o smoke.elf smoke.bin smoke.map smoke.dis
