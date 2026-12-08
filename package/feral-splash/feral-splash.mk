# SPDX-License-Identifier: GPL-3.0-or-later
FERAL_SPLASH_VERSION = 1
FERAL_SPLASH_SITE = $(BR2_EXTERNAL_FERAL_PATH)/package/feral-splash
FERAL_SPLASH_SITE_METHOD = local
FERAL_SPLASH_LICENSE = GPL-3.0-or-later
# already built for the boot logo
FERAL_SPLASH_DEPENDENCIES = host-imagemagick
FERAL_SPLASH_INSTALL_IMAGES = YES

define FERAL_SPLASH_BUILD_CMDS
	$(TARGET_CC) $(TARGET_CFLAGS) $(TARGET_LDFLAGS) -o $(@D)/feral-splash $(@D)/feral-splash.c
	$(HOST_DIR)/bin/convert $(@D)/update.png -background black -flatten \
		-resize '960x540>' -gravity center -extent 960x540 \
		-depth 8 ppm:$(@D)/update.ppm
endef

define FERAL_SPLASH_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/feral-splash $(TARGET_DIR)/usr/bin/feral-splash
	$(INSTALL) -D -m 0644 $(@D)/update.ppm $(TARGET_DIR)/usr/share/feral/update.ppm
endef

# this version's picture, shown by devices while they update to it
define FERAL_SPLASH_INSTALL_IMAGES_CMDS
	gzip -9 -c $(@D)/update.ppm > $(BINARIES_DIR)/feral-update.ppm.gz
endef

$(eval $(generic-package))
