if [ "$(id -u)" = 0 ] && /usr/lib/feral/default-password; then
    echo "SSH is off. To turn it on, run passwd, then reboot."
fi
