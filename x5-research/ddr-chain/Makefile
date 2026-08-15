PREFIX ?= mipsel-elf-
CC = $(PREFIX)gcc
LD = $(PREFIX)ld
OBJCOPY = $(PREFIX)objcopy
CFLAGS = -march=mips32 -mno-abicalls -fno-pic -G0 -Os -Wall -Wextra \
	-ffreestanding -fno-builtin -fomit-frame-pointer -nostdlib

all: lz4-chain.bin

lz4-chain.o: lz4-chain.c
	$(CC) $(CFLAGS) -c -o $@ $<

lz4-chain.elf: lz4-chain.o linker.ld
	$(LD) -EL -T linker.ld -Map lz4-chain.map -o $@ lz4-chain.o

lz4-chain.bin: lz4-chain.elf
	$(OBJCOPY) -O binary $< $@

clean:
	rm -f lz4-chain.o lz4-chain.elf lz4-chain.bin lz4-chain.map lz4-chain.dis
