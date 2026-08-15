TOOLCHAIN ?= /opt/rockbox-toolchain/bin/mipsel-elf-
CC := $(TOOLCHAIN)gcc
OBJCOPY := $(TOOLCHAIN)objcopy
OBJDUMP := $(TOOLCHAIN)objdump
CFLAGS := -Os -std=c99 -ffreestanding -fno-builtin -fno-stack-protector \
          -mips32 -EL -msoft-float -mno-abicalls -fno-pic -G0 \
          -Wall -Wextra -Werror
LDFLAGS := -nostdlib -Wl,-T,linker.ld -Wl,-Map,factory-loader.map \
           -Wl,--build-id=none -Wl,--gc-sections

all: factory-loader.bin factory-loader.dis

factory-loader.o: factory-loader.c
	$(CC) $(CFLAGS) -ffunction-sections -fdata-sections -c -o $@ $<

factory-loader.elf: factory-loader.o linker.ld
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ factory-loader.o

factory-loader.bin: factory-loader.elf
	$(OBJCOPY) -O binary $< $@

factory-loader.dis: factory-loader.elf
	$(OBJDUMP) -d -S $< > $@

bundle: all
	python3 build_bundle.py factory-loader.bin \
		../../artifacts/usb-mode-selector-v142-files-ack/rockbox.x5 \
		../../utils/hwstub/stub/jz4760b/build/hwstub.bin \
		factory-bundle.dec.bin factory.x5

clean:
	rm -f factory-loader.o factory-loader.elf factory-loader.bin \
		factory-loader.dis factory-loader.map factory-bundle.dec.bin factory.x5

.PHONY: all bundle clean
