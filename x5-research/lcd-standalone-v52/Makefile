PREFIX ?= mipsel-linux-gnu-
CC := $(PREFIX)gcc
LD := $(PREFIX)ld
OBJCOPY := $(PREFIX)objcopy
OBJDUMP := $(PREFIX)objdump

CFLAGS := -march=mips32 -mno-abicalls -fno-pic -G0 -Os -Wall -Wextra \
          -ffreestanding -fno-builtin -fomit-frame-pointer -nostdlib
LDFLAGS := -EL -T linker.ld -Map lcd-probe.map

.PHONY: all clean

all: lcd-probe.bin lcd-probe.dis

lcd-probe.o: lcd-probe.c
	$(CC) $(CFLAGS) -c -o $@ $<

lcd-probe.elf: lcd-probe.o linker.ld
	$(LD) $(LDFLAGS) -o $@ lcd-probe.o

lcd-probe.bin: lcd-probe.elf
	$(OBJCOPY) -O binary $< $@

lcd-probe.dis: lcd-probe.elf
	$(OBJDUMP) -d $< > $@

clean:
	rm -f lcd-probe.o lcd-probe.elf lcd-probe.bin lcd-probe.map lcd-probe.dis
