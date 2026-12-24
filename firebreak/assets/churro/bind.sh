#!/sbin/sh
exec >>/tmp/churro-usb.log 2>&1
echo "Binding Churro TWRP ADB"
for udc in /sys/class/udc/*; do
    [ -e "$udc" ] || continue
    echo "${udc##*/}" > /config/usb_gadget/g1/UDC
done
