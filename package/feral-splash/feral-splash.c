// SPDX-License-Identifier: GPL-3.0-or-later
// Pass stdin to stdout, showing a loaf cat and a progress bar meanwhile.
// On the device's own console it draws on the screen; elsewhere (SSH) it
// prints text on stderr.
//
// usage: feral-splash [--hold] TOTAL_BYTES [image.ppm]
//        feral-splash --lock       freeze the screen as it is, nothing is drawn over it
//        feral-splash --restore    give the console back
// With --hold the picture stays after the input ends, until --restore.
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/kd.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define IMAGE "/usr/share/feral/update.ppm"
#define ORANGE 0xff7a00
#define DARK 0x442000

static uint8_t *fb;
static int width, height, stride, bytes, rotate;	// the physical screen
static int left, top;					// image corner
static struct fb_var_screeninfo var;
static int graphics;
static int con = 2;					// fd of the screen's console

static void restore(void)
{
	if (graphics)
		ioctl(con, KDSETMODE, KD_TEXT);
	graphics = 0;
}

// set the console to KD_TEXT or KD_GRAPHICS, from another process
static int set_mode(int mode)
{
#ifdef TEST
	(void)mode;
	return 0;
#else
	int fd = open("/dev/tty0", O_RDWR | O_NOCTTY);

	return fd < 0 || ioctl(fd, KDSETMODE, mode);
#endif
}

static void on_signal(int sig)
{
	restore();
	_exit(128 + sig);
}

static uint32_t channel(uint32_t v, struct fb_bitfield f)
{
	return (v >> (8 - f.length)) << f.offset;
}

// x and y are as the user sees the screen, after console rotation
static void pixel(int x, int y, uint32_t rgb)
{
	int px = x, py = y;

	if (rotate == 1) {
		px = width - 1 - y;
		py = x;
	} else if (rotate == 2) {
		px = width - 1 - x;
		py = height - 1 - y;
	} else if (rotate == 3) {
		px = y;
		py = height - 1 - x;
	}
	if (px < 0 || py < 0 || px >= width || py >= height)
		return;
	uint32_t v = channel(rgb >> 16 & 255, var.red) |
		     channel(rgb >> 8 & 255, var.green) |
		     channel(rgb & 255, var.blue);
	memcpy(fb + py * stride + px * bytes, &v, bytes);
}

static void rect(int x, int y, int w, int h, uint32_t rgb)
{
	for (int j = y; j < y + h; j++)
		for (int i = x; i < x + w; i++)
			pixel(i, j, rgb);
}

static int open_screen(void)
{
	struct fb_fix_screeninfo fix;
#ifdef TEST
	int fd = open(getenv("TEST_FB"), O_RDWR);
	var.xres = 720, var.yres = 1080, var.bits_per_pixel = 32;
	var.red = (struct fb_bitfield){16, 8, 0};
	var.green = (struct fb_bitfield){8, 8, 0};
	var.blue = (struct fb_bitfield){0, 8, 0};
	fix.line_length = 720 * 4;
	rotate = 1;
#else
	int mode, fd;
	FILE *f;

	// the picture goes on the local screen even when run over ssh
	fd = open("/dev/tty0", O_RDWR | O_NOCTTY);
	if (fd >= 0)
		con = fd;
	if (ioctl(con, KDGETMODE, &mode))
		return 0;
	fd = open("/dev/fb0", O_RDWR);
	if (fd < 0 || ioctl(fd, FBIOGET_VSCREENINFO, &var) ||
	    ioctl(fd, FBIOGET_FSCREENINFO, &fix))
		return 0;
	f = fopen("/sys/class/graphics/fbcon/rotate", "r");
	if (f) {
		if (fscanf(f, "%d", &rotate) != 1)
			rotate = 0;
		fclose(f);
	}
#endif
	width = var.xres, height = var.yres;
	stride = fix.line_length, bytes = var.bits_per_pixel / 8;
	if (fd < 0 || (bytes != 2 && bytes != 4))
		return 0;
	fb = mmap(NULL, (size_t)stride * height, PROT_READ | PROT_WRITE,
		  MAP_SHARED, fd, 0);
	return fb != MAP_FAILED;
}

static int draw_image(const char *path)
{
	int w, h, max;
	FILE *f = fopen(path, "rb");

	if (!f)
		return 0;
	// the file may come from a release, so do not trust its size
	if (fscanf(f, "P6 %d %d %d", &w, &h, &max) != 3 || max != 255 ||
	    w < 1 || h < 1 || w > 1920 || h > 1080) {
		fclose(f);
		return 0;
	}
	fgetc(f);
	int sw = rotate & 1 ? height : width, sh = rotate & 1 ? width : height;
	left = (sw - w) / 2, top = (sh - h) / 2;
	signal(SIGINT, on_signal);
	signal(SIGTERM, on_signal);
	signal(SIGHUP, on_signal);
#ifndef TEST
	if (ioctl(con, KDSETMODE, KD_GRAPHICS)) {
		fclose(f);
		return 0;
	}
	graphics = 1;
#endif
	rect(0, 0, sw, sh, 0);
	for (int y = 0; y < h; y++)
		for (int x = 0; x < w; x++) {
			uint8_t p[3];
			if (fread(p, 1, 3, f) != 3)
				break;
			pixel(left + x, top + y, p[0] << 16 | p[1] << 8 | p[2]);
		}
	fclose(f);
	rect(left + 240, top + 478, 480, 22, DARK);
	return 1;
}

int main(int argc, char **argv)
{
	static char buf[1 << 16];
	long long total, done = 0;
	int gfx, last = -1, tty = isatty(2), remote, m, hold = 0;
	ssize_t n;

	while (argc > 1 && !strncmp(argv[1], "--", 2)) {
		if (!strcmp(argv[1], "--hold"))
			hold = 1;
		else if (!strcmp(argv[1], "--lock"))
			return set_mode(KD_GRAPHICS);
		else if (!strcmp(argv[1], "--restore"))
			return set_mode(KD_TEXT);
		else
			return 2;
		argc--, argv++;
	}
	total = argc > 1 ? atoll(argv[1]) : 0;
	signal(SIGPIPE, SIG_IGN);
	gfx = open_screen() && draw_image(argc > 2 ? argv[2] : IMAGE);
	// over ssh the screen shows the picture, so the terminal gets the bar
	remote = gfx && tty && ioctl(2, KDGETMODE, &m);
	FILE *log = fopen("/dev/kmsg", "w");
	if (log) {
		fprintf(log, "feral: splash: %s\n", gfx ? "picture" : "text");
		fclose(log);
	}
	if (!gfx)
		fputs("\n   /\\_/\\\n"
		      "  ( -.- )_______\n"
		      "  (  u   u      )\n"
		      "   \\___________/~~\n\n"
		      "  Updating\n  Do not unplug\n\n", stderr);

	while ((n = read(0, buf, sizeof(buf))) > 0) {
		for (ssize_t off = 0, w; off < n; off += w)
			if ((w = write(1, buf + off, n - off)) <= 0) {
				restore();
				return 1;
			}
		done += n;
		if (total <= 0)
			continue;
		int pc = done >= total ? 100 : (int)(done * 100 / total);
		if (pc == last)
			continue;
		last = pc;
		if (gfx) {
			rect(left + 240, top + 478, 480 * pc / 100, 22, ORANGE);
		}
		if (!gfx ? tty : remote) {
			char bar[31];
			memset(bar, '.', 30);
			memset(bar, '#', 30 * pc / 100);
			bar[30] = 0;
			fprintf(stderr, "\r  [%s] %3d%%", bar, pc);
		}
	}
	// held: the picture stays up, whoever started this puts the console back
	if (hold && n >= 0)
		graphics = 0;
	restore();
	if (!gfx || remote)
		fputc('\n', stderr);
	return n < 0;
}
