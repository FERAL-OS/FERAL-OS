// SPDX-License-Identifier: GPL-3.0-or-later
// Show a picture on the built-in screen while the console is on HDMI. It gives
// that screen a buffer of its own and holds it until killed.
//
// usage: feral-dock [image.ppm]
#include <drm/drm.h>
#include <drm/drm_mode.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define IMAGE "/usr/share/feral/dock.ppm"
#define MAX_IDS 16

#define PTR(p) ((uint64_t)(uintptr_t)(p))

// find the built-in screen's connector and the CRTC driving it
static int find_panel(int fd, uint32_t *conn_id, uint32_t *crtc_id)
{
	uint32_t conns[MAX_IDS];
	struct drm_mode_card_res res = {0};

	res.count_connectors = MAX_IDS;
	res.connector_id_ptr = PTR(conns);
	if (ioctl(fd, DRM_IOCTL_MODE_GETRESOURCES, &res))
		return 0;
	for (unsigned i = 0; i < res.count_connectors && i < MAX_IDS; i++) {
		// asking for one mode stops the kernel probing the connector again
		struct drm_mode_modeinfo mode;
		struct drm_mode_get_connector conn = {0};

		conn.connector_id = conns[i];
		conn.count_modes = 1;
		conn.modes_ptr = PTR(&mode);
		if (ioctl(fd, DRM_IOCTL_MODE_GETCONNECTOR, &conn) ||
		    conn.connector_type != DRM_MODE_CONNECTOR_DSI)
			continue;
		struct drm_mode_get_encoder enc = {0};
		enc.encoder_id = conn.encoder_id;
		if (ioctl(fd, DRM_IOCTL_MODE_GETENCODER, &enc) || !enc.crtc_id)
			return 0;
		*conn_id = conns[i];
		*crtc_id = enc.crtc_id;
		return 1;
	}
	return 0;
}

// The picture is landscape and the panel is portrait, mounted turned a quarter
// the same way as the console (fbcon=rotate:1).
static int draw(const char *path, uint8_t *fb, int width, int height, int pitch)
{
	int w, h, max;
	FILE *f = fopen(path, "rb");

	if (!f)
		return 0;
	if (fscanf(f, "P6 %d %d %d", &w, &h, &max) != 3 || max != 255 ||
	    w < 1 || h < 1 || w > 1920 || h > 1920) {
		fclose(f);
		return 0;
	}
	fgetc(f);
	int left = (height - w) / 2, top = (width - h) / 2;
	for (int y = 0; y < h; y++)
		for (int x = 0; x < w; x++) {
			uint8_t p[3];
			if (fread(p, 1, 3, f) != 3) {
				fclose(f);
				return 0;
			}
			int px = width - 1 - (top + y), py = left + x;
			if (px < 0 || py < 0 || px >= width || py >= height)
				continue;
			uint32_t v = (uint32_t)p[0] << 16 | p[1] << 8 | p[2];
			memcpy(fb + (size_t)py * pitch + px * 4, &v, 4);
		}
	fclose(f);
	return 1;
}

int main(int argc, char **argv)
{
	uint32_t conn_id = 0, crtc_id = 0;
	int fd = -1;

	for (int i = 0; i < 4; i++) {
		char name[32];
		snprintf(name, sizeof(name), "/dev/dri/card%d", i);
		fd = open(name, O_RDWR | O_CLOEXEC);
		if (fd >= 0 && find_panel(fd, &conn_id, &crtc_id))
			break;
		if (fd >= 0)
			close(fd);
		fd = -1;
	}
	if (fd < 0) {
		fputs("feral-dock: no built-in screen in use\n", stderr);
		return 1;
	}

	struct drm_mode_crtc crtc = {0};
	crtc.crtc_id = crtc_id;
	if (ioctl(fd, DRM_IOCTL_MODE_GETCRTC, &crtc) || !crtc.mode_valid) {
		perror("feral-dock: get mode");
		return 1;
	}
	int width = crtc.mode.hdisplay, height = crtc.mode.vdisplay;

	struct drm_mode_create_dumb dumb = {0};
	dumb.width = width, dumb.height = height, dumb.bpp = 32;
	if (ioctl(fd, DRM_IOCTL_MODE_CREATE_DUMB, &dumb)) {
		perror("feral-dock: buffer");
		return 1;
	}
	struct drm_mode_map_dumb map = {0};
	map.handle = dumb.handle;
	if (ioctl(fd, DRM_IOCTL_MODE_MAP_DUMB, &map)) {
		perror("feral-dock: map");
		return 1;
	}
	uint8_t *fb = mmap(NULL, dumb.size, PROT_READ | PROT_WRITE, MAP_SHARED,
			   fd, map.offset);
	if (fb == MAP_FAILED) {
		perror("feral-dock: mmap");
		return 1;
	}
	memset(fb, 0, dumb.size);
	if (!draw(argc > 1 ? argv[1] : IMAGE, fb, width, height, dumb.pitch)) {
		fputs("feral-dock: cannot read the picture\n", stderr);
		return 1;
	}

	struct drm_mode_fb_cmd cmd = {0};
	cmd.width = width, cmd.height = height, cmd.pitch = dumb.pitch;
	cmd.bpp = 32, cmd.depth = 24, cmd.handle = dumb.handle;
	if (ioctl(fd, DRM_IOCTL_MODE_ADDFB, &cmd)) {
		perror("feral-dock: framebuffer");
		return 1;
	}
	crtc.fb_id = cmd.fb_id;
	crtc.x = crtc.y = 0;
	crtc.set_connectors_ptr = PTR(&conn_id);
	crtc.count_connectors = 1;
	if (ioctl(fd, DRM_IOCTL_MODE_SETCRTC, &crtc)) {
		perror("feral-dock: show");
		return 1;
	}
	// let the console carry on with HDMI
	ioctl(fd, DRM_IOCTL_DROP_MASTER, 0);
	for (;;)
		pause();
}
