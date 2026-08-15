#!/bin/sh
set -eu

project=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
rockbox=$(CDPATH= cd -- "$project/../rockbox" && pwd)
tool_bin="$project/mips-toolchain/usr/bin"
binutils_bin="$project/mips-tools/usr/bin"

export PATH="$tool_bin:$binutils_bin:/usr/bin:/bin"
export LD_LIBRARY_PATH="$project/mips-tools/usr/lib/aarch64-linux-gnu"

ln -sf mipsel-linux-gnu-gcc-13 "$tool_bin/mipsel-linux-gnu-gcc"
ln -sf mipsel-linux-gnu-cpp-13 "$tool_bin/mipsel-linux-gnu-cpp"
ln -sf "$binutils_bin/mipsel-linux-gnu-as" "$tool_bin/as"
ln -sf "$binutils_bin/mipsel-linux-gnu-ld" "$tool_bin/ld"
ln -sf "$binutils_bin/mipsel-linux-gnu-objcopy" "$tool_bin/mipsel-linux-gnu-objcopy"

(
    cd "$rockbox/utils/jz4760_tools"
    PATH=/usr/bin:/bin g++ -O2 -Wall -o packtools packtools.cpp
)

target="$rockbox/utils/hwstub/stub/jz4760b"
prefix="$tool_bin/mipsel-linux-gnu-"
flags="-march=mips32 -G0 -mno-abicalls -fno-pic"
make -C "$target" clean PREFIX="$prefix" GCCOPTS="$flags"
make -C "$target" PREFIX="$prefix" GCCOPTS="$flags"

mkdir -p "$project/build"
cp "$target/build/hwstub.bin" "$project/build/hwstub.bin"
cp "$target/build/hwstub.elf" "$project/build/hwstub.elf"
cp "$target/build/factory.x1" "$project/build/factory.x1"
sha256sum "$project/build/hwstub.bin" "$project/build/hwstub.elf" "$project/build/factory.x1"
