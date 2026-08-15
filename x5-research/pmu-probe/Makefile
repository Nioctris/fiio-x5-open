PREFIX ?= mipsel-linux-gnu-
CC := $(PREFIX)gcc
LD := $(PREFIX)ld
OBJCOPY := $(PREFIX)objcopy
OBJDUMP := $(PREFIX)objdump
CFLAGS := -march=mips32 -mno-abicalls -fno-pic -G0 -Os -Wall -Wextra \
          -ffreestanding -fno-builtin -fomit-frame-pointer -nostdlib
LDFLAGS := -EL -T linker.ld -Map pmu-probe.map

.PHONY: all clean
all: pmu-probe.bin pmu-probe.dis
pmu-probe.o: pmu-probe.c
	$(CC) $(CFLAGS) -c -o $@ $<
pmu-probe.elf: pmu-probe.o linker.ld
	$(LD) $(LDFLAGS) -o $@ pmu-probe.o
pmu-probe.bin: pmu-probe.elf
	$(OBJCOPY) -O binary $< $@
pmu-probe.dis: pmu-probe.elf
	$(OBJDUMP) -d $< > $@
clean:
	rm -f pmu-probe.o pmu-probe.elf pmu-probe.bin pmu-probe.map pmu-probe.dis
