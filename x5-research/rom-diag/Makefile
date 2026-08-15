CROSS ?= /opt/rockbox-toolchain/bin/mipsel-elf-
CFLAGS := -march=mips32 -mabi=32 -EL -G0 -mno-abicalls -fno-pic

all: rtc-marker.bin

rtc-marker.o: rtc-marker.S
	$(CROSS)gcc $(CFLAGS) -c -o $@ $<

rtc-marker.elf: rtc-marker.o linker.ld
	$(CROSS)ld -EL -T linker.ld -Map rtc-marker.map -o $@ rtc-marker.o

rtc-marker.bin: rtc-marker.elf
	$(CROSS)objcopy -O binary $< $@

clean:
	rm -f rtc-marker.o rtc-marker.elf rtc-marker.bin rtc-marker.map rtc-marker.dis

.PHONY: all clean
