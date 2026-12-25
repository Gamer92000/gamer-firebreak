#!/sbin/sh
exec >>/tmp/ganache-usb.log 2>&1
echo "Binding Ganache TWRP ADB"
for udc in /sys/class/udc/*; do
    [ -e "$udc" ] || continue
    echo "${udc##*/}" > /config/usb_gadget/g1/UDC
done
