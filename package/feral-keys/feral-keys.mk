# SPDX-License-Identifier: GPL-3.0-or-later
FERAL_KEYS_VERSION = 1
FERAL_KEYS_SITE = $(BR2_EXTERNAL_FERAL_PATH)/package/feral-keys
FERAL_KEYS_SITE_METHOD = local
FERAL_KEYS_LICENSE = GPL-3.0-or-later

define FERAL_KEYS_BUILD_CMDS
	$(TARGET_CC) $(TARGET_CFLAGS) $(TARGET_LDFLAGS) -o $(@D)/feral-keys $(@D)/feral-keys.c
endef

define FERAL_KEYS_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/feral-keys $(TARGET_DIR)/usr/bin/feral-keys
endef

$(eval $(generic-package))
