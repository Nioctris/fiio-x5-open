PREFIX ?= /opt/rockbox-toolchain/bin/mipsel-elf-
CC := $(PREFIX)gcc
LD := $(PREFIX)ld
OBJCOPY := $(PREFIX)objcopy
OBJDUMP := $(PREFIX)objdump
CFLAGS := -march=mips32 -mno-abicalls -fno-pic -G0 -Os -Wall -Wextra \
          -ffreestanding -fno-builtin -fomit-frame-pointer -nostdlib
LDFLAGS := -EL -T linker.ld -Map msc-probe.map

.PHONY: all clean
all: msc-probe.bin msc-probe.dis msc-probe-sdram.bin msc-probe-sdram.dis
msc-probe.o: msc-probe.c
	$(CC) $(CFLAGS) -c -o $@ $<
msc-probe.elf: msc-probe.o linker.ld
	$(LD) $(LDFLAGS) -o $@ msc-probe.o
msc-probe.bin: msc-probe.elf
	$(OBJCOPY) -O binary $< $@
msc-probe.dis: msc-probe.elf
	$(OBJDUMP) -d $< > $@
msc-probe-sdram.elf: msc-probe.o linker-sdram.ld
	$(LD) -EL -T linker-sdram.ld -Map msc-probe-sdram.map -o $@ msc-probe.o
msc-probe-sdram.bin: msc-probe-sdram.elf
	$(OBJCOPY) -O binary $< $@
msc-probe-sdram.dis: msc-probe-sdram.elf
	$(OBJDUMP) -d $< > $@
clean:
	rm -f msc-probe.o msc-probe.elf msc-probe.bin msc-probe.map msc-probe.dis \
		msc-probe-sdram.elf msc-probe-sdram.bin msc-probe-sdram.map msc-probe-sdram.dis
