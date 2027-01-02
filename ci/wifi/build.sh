#!/bin/bash
# Build the MediaTek connectivity modules against an already built 6.18 tree.
# usage: build.sh <kernel out dir> <modules dir> <device-modules dir> <output dir> [make args...]
set -eo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$(realpath "$1"); V=$(realpath "$2"); D=$(realpath "$3"); mkdir -p "$4"; dest=$(realpath "$4"); shift 4
export DEVICE_MODULES_REL_DIR="$D" DEVCIE_MODULES_INCLUDE='-I$(DEVICE_MODULES_PATH)/include'
C=$V/connectivity
FLAGS="-include $here/compat618.h -Wno-error -Wno-macro-redefined -Wno-missing-prototypes -Wno-unused-variable"
SYMS=""
build() {
  local dir=$1; shift
  echo "::group::${dir##*/connectivity}"
  make -C "$out" -j"$(nproc)" "${MAKE_ARGS[@]}" DEVICE_MODULES_PATH="$D" M="$dir" \
    KBUILD_EXTRA_SYMBOLS="$SYMS" KCFLAGS="$FLAGS" "$@" modules
  SYMS="$SYMS $dir/Module.symvers"
  find "$dir" -name '*.ko' -exec cp {} "$dest/" \;
  echo "::endgroup::"
}
MAKE_ARGS=("$@")
build "$C/connfem" KBUILD_CONNFEM_ENABLED=yes
build "$D/drivers/misc/mediatek/connectivity" CONFIG_MTK_COMBO=m
build "$C/conninfra" CFG_CONNINFRA_COCLOCK_SUPPORT=n
build "$C/wlan/adaptor/build/connac2x" CONNAC_VER=2_0 MODULE_NAME=wmt_chrdev_wifi_connac2
build "$C/wlan/core/gen4m" MODULE_NAME=wlan_drv_gen4m_6893 SEGMENT=SP CONFIG_MTK_CONNSYS_DEDICATED_LOG_PATH=y
# Bluetooth (needs the BTIF UART-DMA driver) and GPS
build "$D/drivers/misc/mediatek/btif" CONFIG_MTK_BTIF=m
build "$C/bt/mt66xx/6893"
build "$C/gps/data_link/plat/v010"
