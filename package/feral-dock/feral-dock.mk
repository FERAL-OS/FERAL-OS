# SPDX-License-Identifier: GPL-3.0-or-later
FERAL_DOCK_VERSION = 1
FERAL_DOCK_SITE = $(BR2_EXTERNAL_FERAL_PATH)/package/feral-dock
FERAL_DOCK_SITE_METHOD = local
FERAL_DOCK_LICENSE = GPL-3.0-or-later
# already built for the boot logo
FERAL_DOCK_DEPENDENCIES = host-imagemagick

define FERAL_DOCK_BUILD_CMDS
	$(TARGET_CC) $(TARGET_CFLAGS) $(TARGET_LDFLAGS) -o $(@D)/feral-dock $(@D)/feral-dock.c
	$(HOST_DIR)/bin/convert $(@D)/dock.png -background black -flatten \
		-resize '1280x720>' -gravity center -extent 1280x720 \
		-depth 8 ppm:$(@D)/dock.ppm
endef

define FERAL_DOCK_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/feral-dock $(TARGET_DIR)/usr/bin/feral-dock
	$(INSTALL) -D -m 0644 $(@D)/dock.ppm $(TARGET_DIR)/usr/share/feral/dock.ppm
endef

$(eval $(generic-package))
