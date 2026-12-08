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
	setenv uuid fe0a10ff-fee1-fee1-fee1-fab001d00005
else
	setenv part 4
	setenv uuid fe0a10ff-fee1-fee1-fee1-fab001d00004
fi
echo "feral: booting system ${boot}"

setenv bootargs earlycon=uart8250,mmio32,0xff1a0000 console=ttyS2,1500000n8 console=tty1 root=PARTUUID=${uuid} rw rootwait panic=10 feral.slot=${boot} fbcon=rotate:1 fbcon=logo-count:1 fbcon=logo-pos:center quiet video=HDMI-A-1:1920x1080@60

load ${devtype} ${devnum}:${part} ${kernel_addr_r} /boot/Image
load ${devtype} ${devnum}:${part} ${fdt_addr_r} /boot/rk3399-clockworkpi-a06.dtb
booti ${kernel_addr_r} - ${fdt_addr_r}
# only reached if that system would not load: restart and fall back
reset
