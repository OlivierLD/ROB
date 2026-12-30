# A script to go to production ! 
## WiP... forever.
To prepare the software to deploy, run the `bash` script `to.prod.sh`.  
For all basic features (the less demanding ones):
```commandline
$ ./to.prod.sh [--basic]
```
or, if you want tides, almanacs publications and more:
```commandline
$ ./to.prod.sh --big
```
By default, you will be prompted at each step, to hit `[return]`.  
This can be avoided by providing an extra `--go` CLI parameter,
like in `./to.prod.sh --big --go` for example.

> A command like `./to.prod.sh --help` will tell you more.

# What this is for
This can be used to create a brand new SD Card for the Raspberry Pi,
as explained [here](../NMEA-multiplexer-basic/HOWTO.md)

# To create a HotSpot for/from the Raspberry Pi
With `nmcli`, see [here](../../../HintsAndTips.md#nmcli).

The archive generated above comes with a folder called `scripts`, that contain scripts
that can be run from a `/etc/rc.local` to create the required HotSpot (see `mk-hotspot.sh`, or `mk.hotspot.sh`)
when the Raspberry Pi boots.  
See also the other scripts in the same folder

# What you'll get
You will - when deployed on the destination machine - have a Web UI like
[this](https://htmlpreview.github.io/?https://github.com/OlivierLD/ROB/blob/master/raspberry-sailor/MUX-implementations/RESTNavServer/launchers/web/index.html) (this UI has some limits... Yours would work much better).

---