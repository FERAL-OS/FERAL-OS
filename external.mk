# SPDX-License-Identifier: GPL-3.0-or-later

# Keep the builder's username and PC name out of the kernel
export KBUILD_BUILD_USER := feral
export KBUILD_BUILD_HOST := feral

include $(sort $(wildcard $(BR2_EXTERNAL_FERAL_PATH)/package/*/*.mk))
