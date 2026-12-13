#!/bin/bash
# Build DipStick for the 2.8" NanoVNA V2_2 (ILI9341, 320 x 240 landscape / 240 x 320 portrait).
# Output: binary.bin, linked at 0x08004000.
set -euo pipefail
cd "$(dirname "$0")"
LD=./gd32f303cc_with_bootloader_saa2n.ld
FLAGS="-DSWEEP_POINTS_MAX=201 -DSAVEAREA_MAX=5 -DSAVEAREA_BYTES_CFG=12288 -DAPP_FLASH_END=0x08030000"
[ -f libopencm3/include/libopencm3/stm32/f1/nvic.h ] || \
  make -C libopencm3 include/libopencm3/stm32/f1/irq.json.genhdr
[ -f libopencm3/lib/libopencm3_gd32f3_nofpu.a ] || \
  make -C libopencm3 SRCLIBDIR="$PWD/libopencm3/lib" TARGETS="gd32/f3_nofpu"
make clean >/dev/null
LOG=build28.log
make -j2 -o "$LD" BOARDNAME=board_v2_2 EXTRA_CFLAGS="$FLAGS" LDSCRIPT="$LD" DT=1 >"$LOG" 2>&1 || { grep -E "error" "$LOG" | head -30; exit 1; }
grep -A3 "Memory region" "$LOG"
VT=$(arm-none-eabi-nm binary.elf | awk '$3=="vector_table"{print $1}')
[ "$VT" = 08004000 ] || { echo "vector_table at $VT, expected 08004000"; exit 1; }
echo "OK: vector_table 0x$VT, $(stat -c %s binary.bin) bytes"
