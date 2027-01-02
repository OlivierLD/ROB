#!/bin/bash 
#
# Same as mk.hotspot.sh, but with hard-coded values - wlan0 RPiNetwork PassWord.
#
echo -e "Creating hotspot..."
#
sleep 30
#
nmcli device disconnect wlan0
nmcli device wifi hotspot ssid RPiNetwork password PassWord
#
nmcli dev wifi show-password