if [ "$(id -u)" = 0 ] && /usr/lib/feral/default-password; then
    printf '\033[33m%s\033[0m\n' "SSH is off. To turn it on, run passwd, then reboot."
fi
