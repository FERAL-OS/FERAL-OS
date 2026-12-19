# CHANGEME: everything marked CHANGEME is specific to the device. The slot logic is not:
# it reads slot and try from slot.env on the boot partition, boots slot a or b by partition
# UUID (the UUIDs must match genimage.cfg), records an update attempt before booting it,
# passes feral.slot=<a|b> on the command line, and resets if the system will not load so
# that it falls back to the known good one. Check ${kernel_addr_r} and ${fdt_addr_r} are
# set by this chip's U-Boot, and that "booti" is right for the kernel image (arm64: Image).
# feral OS boot script: pick system slot a or b, with fallback.
# slot = the known good system, try = a new one to boot once.
setenv slot a
setenv try none
setenv tried 0
if load ${devtype} ${devnum}:${distro_bootpart} ${ramdisk_addr_r} slot.env; then
	env import -t ${ramdisk_addr_r} ${filesize}
fi

setenv boot ${slot}
if test "${try}" != "none"; then
	if test "${tried}" = "0"; then
		# record the attempt first: boot it only if that worked
		setenv tried 1
		env export -t ${ramdisk_addr_r} slot try tried
		if fatwrite ${devtype} ${devnum}:${distro_bootpart} ${ramdisk_addr_r} slot.env ${filesize}; then
			setenv boot ${try}
		fi
	fi
fi

if test "${boot}" = "b"; then
	setenv part 5
	setenv uuid 00000000-0000-0000-0000-000000000005
else
	setenv part 4
	setenv uuid 00000000-0000-0000-0000-000000000004
fi
echo "feral: booting system ${boot}"

setenv bootargs CHANGEME_CONSOLE_AND_DISPLAY_ARGS root=PARTUUID=${uuid} rw rootwait panic=10 feral.slot=${boot} quiet

load ${devtype} ${devnum}:${part} ${kernel_addr_r} /boot/Image
load ${devtype} ${devnum}:${part} ${fdt_addr_r} /boot/CHANGEME-board.dtb
booti ${kernel_addr_r} - ${fdt_addr_r}
# only reached if that system would not load: restart and fall back
reset
