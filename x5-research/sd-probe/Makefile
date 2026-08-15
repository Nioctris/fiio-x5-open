PREFIX ?= /opt/rockbox-toolchain/bin/mipsel-elf-
CC := $(PREFIX)gcc
LD := $(PREFIX)ld
OBJCOPY := $(PREFIX)objcopy
OBJDUMP := $(PREFIX)objdump

CFLAGS := -march=mips32 -mno-abicalls -fno-pic -G0 -Os -Wall -Wextra \
          -ffreestanding -fno-builtin -fomit-frame-pointer -nostdlib
LDFLAGS := -EL -T linker.ld -Map sd-probe.map

.PHONY: all clean
all: sd-probe.bin sd-probe.dis

sd-probe.o: sd-probe.c
	$(CC) $(CFLAGS) -c -o $@ $<

sd-probe.elf: sd-probe.o linker.ld
	$(LD) $(LDFLAGS) -o $@ sd-probe.o

sd-probe.bin: sd-probe.elf
	$(OBJCOPY) -O binary $< $@

sd-probe.dis: sd-probe.elf
	$(OBJDUMP) -d $< > $@

clean:
	rm -f sd-probe.o sd-probe.elf sd-probe.bin sd-probe.map sd-probe.dis
