#!/bin/bash
# Build the Mali r49p1 kernel driver (mali_kbase.ko) against an already built 6.18 tree.
# usage: build.sh <kernel out dir> <modules dir> <output dir> [make args...]
set -eo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$(realpath "$1"); V=$(realpath "$2"); mkdir -p "$3"; dest=$(realpath "$3"); shift 3
M=$V/gpu/gpu_mali/mali_avalon/mali-r49p1/drivers/gpu/arm/midgard
FLAGS="-include $here/../wifi/compat618.h -Wno-error -Wno-macro-redefined -Wno-missing-prototypes -Wno-unused-variable"
FLAGS="$FLAGS -DCONFIG_MALI_MIDGARD_MODULE=1 -DCONFIG_MALI_REAL_HW=1 -DCONFIG_MALI_DEVFREQ=1 -I$M/include"
make -C "$out" -j"$(nproc)" "$@" M="$M" KCFLAGS="$FLAGS" \
  CONFIG_MALI_MIDGARD=m CONFIG_MALI_REAL_HW=y CONFIG_MALI_DEVFREQ=y \
  CONFIG_MALI_PLATFORM_NAME=devicetree CONFIG_MTK_GPU_VERSION=none CONFIG_ANDROID=n modules
cp "$M/mali_kbase.ko" "$dest/"
