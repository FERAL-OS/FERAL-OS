# SPDX-License-Identifier: GPL-3.0-or-later
FERAL_CLOCK_VERSION = 1
FERAL_CLOCK_SITE = $(BR2_EXTERNAL_FERAL_PATH)/package/feral-clock
FERAL_CLOCK_SITE_METHOD = local
FERAL_CLOCK_LICENSE = GPL-3.0-or-later

define FERAL_CLOCK_BUILD_CMDS
	$(TARGET_CC) $(TARGET_CFLAGS) $(TARGET_LDFLAGS) -o $(@D)/clock $(@D)/clock.c
endef

define FERAL_CLOCK_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/clock $(TARGET_DIR)/usr/bin/clock
endef

$(eval $(generic-package))
