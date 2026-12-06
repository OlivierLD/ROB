# From scratch
### _An example_: how to setup a new Raspberry Pi for a minimalist Nav Station.
##### A tracker for less than $50...

- Also look at this [summary](./use_cases/summary.md).

We will be setting up a [Raspberry Pi Zero W](https://www.raspberrypi.com/products/raspberry-pi-zero-w/) with an [e-ink 2.13" bonnet](https://learn.adafruit.com/2-13-in-e-ink-bonnet?view=all).  
> As you would see below, this is just _an example_ of configuration, used to explain the way it goes.
> Several other configurations are available, using the same process and guidelines.  

The e-ink technology is quite interesting here, in the sense that it consumes energy _**only**_ when updating the screen. Once something
is displayed on the screen, you can pull the plug, whatever's displayed remains displayed.  
As you would see below, there is a web interface that can be used to see - among others - the data displayed on the screen.
But having the screen allows you not to use any other device to get to the data.

In the use-case presented here, the NMEA-multiplexer will:
- Read a GPS
- Log the data into a file
- Display the data on the e-ink screen
  - The two buttons on the screen's bonnet can be used to scroll through the available data
- Broadcast the data on TCP:7001
- Host Web Pages to display the data, manage the system, manage the log files.

The server (aka _Mux_) will be automatically started when the Raspberry Pi boots. In this example,
the multiplexer is driven by the configuration file `nmea.mux.gps.nmea-fwd.yaml`.

> _Reminder_ : The `server` is a component that can
> - Create its own hotspot network
>   - For details, see the scripts like `rc.local.ssd1306.gps.sh`, `connect-network.sh`, `disable-hotspot.sh`
> - Read the NMEA flow and manage the data (transform, forward, log, etc)
> - Serve static HTML requests (HTML, JS, CSS, images, etc)
> - Serve REST requests
> 
> Some already existing components can already fulfill this kind of needs, the reason why it's
> been re-written (from scratch) is to make it as small as possible (in disk space, and memory footprint). As it is, it is not 100% J2EE compliant
> but it is good enough for the current purpose. In addition, it can read _**all**_ the static resources mentioned above from a zip file.
> This considerably reduces - again - the required disk space.
> 
> Many user interfaces (if not all) are written in HTML and related technologies. They use absolutely _**NO**_ external libraries.
> All you need to display the UI is a (recent) browser, compatible with HTML5, ES6, and CSS3. There is absolutely _**nothing**_ else to install.  
> The server creates its own network, but again, Internet is not required. 

We do the build on one machine, where the git repo has been cloned, and we deploy on the Raspberry Pi
only the parts required at runtime.
The build is a demanding operation, the Raspberry Pi Zero could do it, but it would indeed take quite some time.
A more powerful machine is more suitable for this kind of process.  
The process goes in two main big steps (also summarized [here](use_cases/summary/summary.md)).

- **Step One**: you clone this repo, do the build, and package for deployment.
  - This step requires a bit more resources than the next one.
  - You will need an Internet connection, a keyboard and a screen.
- **Step Two**: you setup the Raspberry Pi, and make it ready for duty.
  - You start from a freshly flashed SD card, setup the system to emit its own network,
    install the required softwares and configure them.
  - Configuration steps will require an Internet connection.
  - Once the configuration is completed, the Internet connection is not required anymore, 
    `ssh` and `scp` will do the job.
    - Note: `VNC` could also be an option to access the Graphical Desktop running on the Raspberry Pi.
      But this could be too demanding for a Raspberry Pi Zero (but it works)... To enable it, use
      `raspi-config` on the Raspberry Pi, to boot to Desktop, and start the VNC Server.

#### So, let's go.
- Use [Raspberry Pi imager](https://www.raspberrypi.com/software/) to flash a new SD Card.
  - Warning: Use `bookworm`, **_not_** `trixie`, for JDK compatibility reasons
  - Make sure `SSH` is enabled (it's a setting parameter in the Raspberry Pi imager).
  - Create a user named `pi` (this is the name we use below, choose your own if you want to)
  - Choose the version matching the Raspberry Pi you want to run on (A, A+, Zero, 2, 3, 4, 5, etc) 
  - > and **_do make sure you boot the first time on the right machine_**!!  
    Starting an A+ SDCard on an RPi-5 could put you in trouble (when moving back to A+)...   
- Use the script `./to.prod.sh` (in the [ToProd](../ToProd/README.md) module) to package the current software. This step happens on the machine you've cloned the repo on.
  - The script can take a CLI parameter with 2 options:
    - `--basic`, basic config (default)
    - `--big`, more REST request managers, more options
  - _Warning_: For the build, do make sure you use a JDK (Java Development Kit) compatible with your target!  
    If you've installed a JDK8 (see below) on the Raspberry Pi, do the build with a JDK of the same version!  
    Using a JDK11 for the build will not work at runtime on a JDK8.
  - Make sure you package the Python part as well, when prompted.
  - This will prepare a `tar.gz` archive, called - for example - `nmea-dist.tar.gz` (_**you**_ choose the name `nmea-dist` during the build process).
  - Send the archive to the newly flashed Raspberry Pi (change its IP address at will)
    - ` scp nmea-dist.tar.gz pi@192.168.1.15:~`  
      where `nmea-dist` is a name chosen by _**you**_ during the execution of the `to.prod.sh` script, `pi` is the username _**you**_ chose too, and
      `192.168.1.15` is the IP Address of the Raspberry Pi, obtained with an `ifconfig` on the Raspberry Pi, or a [`fing`](https://www.fing.com/) on any machine on the same network as the Raspberry Pi.
- Log on to the new Raspberry Pi, to prepare the new system. This will require an Internet connection.  
  - Using `sudo raspi-config` (or its desktop equivalent, `Preferences` > `Raspberry Pi Configuration`):
    - Boot to Command Line Interface (CLI), Desktop is not required.
    - Make sure `SSH` is enabled.
    - Enable interfaces `SPI`, `I2C`, `Serial Port`
  - Install Java and other required parts
  ```
  sudo apt-get update
  #
  sudo apt-get install openjdk-8-jdk-headless
  ```
  JDK8 will work on any Raspberry Pi I know.  
  Some Raspberry Pi Zero W would not support JDK11, but as long as you know what you're doing,
  you can install it using:
  ```
  sudo apt-get install openjdk-11-jdk
  ```

  ##### The following might be required on recent versions of the RapiOS...
  ```
  sudo apt install default-jre-headless
  sudo apt install default-jdk
  ```
  But be careful, some jdk version might not be compatible with the build (Gradle 7).  
  If JDK 11 cannot be installed, you might want to downgrade the version of the OS (like from `trixie` to `bookworm`).

  - LibRxTx (optional, skip it if you don't know it)
  ```
  sudo apt-get install librxtx-java
  ```
  - Install required Python modules (if any), like here, for example (for the e-ink bonnet)
  ```
  sudo pip3 install adafruit-circuitpython-epd
  ```
Alternatively, in the `tar.gz`, there is a `python/scripts/install.all.sh` that does it (and more) for you. 

Depending on the Python servers you need, do look into the specific code to see what to install with `pip3`...
The above is here for the `e-ink bonnet`. That would be another one for a `SSD1306` (for example).

  - Setup Hotspot (if needed), as explained [here](./HOTSPOT.md).
  - Expand the archive, using a command like `tar -xzvf nmea-dist.tar.gz`
  - Modify the `/etc/rc.local` to start the server when the server boots,
    and issue the required command (links, maps, stty, etc). There is an example in `rc.local.use_case.3.sh`.
- Plug in the GPS and the e-ink screen, and give it a try (see for example the script `start.all.sh`, used as below)
- Try the web interface
  - From a browser on another machine (laptop, cell-phone, tablet, ...), connected on the Raspberry Pi's network, reach
    `http://192.168.50.10:9999/zip/index.html`, and see for yourself!
  - Again, the code of the Web UI is not carved in stone, they're all _examples_ (including the admin pages), suggesting what can be done.
    Do feel free to come up with your own pages!

Now, you're good to go, the Raspberry Pi should not need an Internet connection anymore.

A first test can be done, using `start.all.sh`.
```
$ ./start.all.sh
```
For EINK2-13 (default)
```
$ ./start.all.sh EINK2-13
```
For BME280-SSD
```
$ ./start.all.sh BME280-SSD
```
etc...  
Look at the `start.all.sh` script for details, you can also do a `./start.all.sh --help`.

About the modification of the `/etc/rc.local` script, to start the 
required components when the machine boots,
here are the lines to add to the file, _**before**_ the `exit` statement at the end:
```
#!/bin/bash

. . .

#
# "Link" the Serial Port
stty -F /dev/ttyACM0 raw 4800 cs8 clocal
#
# Start MUX and Co on startup
#
# Start the REST Server for EINK2-13
/home/pi/nmea-dist/python/scripts/start.EINK2-13.REST.server.sh --interactive:false  --machine-name:localhost --port:8080 --verbose:false --data:NAV,POS,SOG,COG --screen-saver:on > /home/pi/nmea-dist/eink2-13.python.log 2>&1
sleep 10
# Start the MUX
cd /home/pi/nmea-dist
nohup ./mux.sh nmea.mux.gps.nmea-fwd.yaml &
#

. . .

exit 0
```
As you can tell: it starts the Python server that takes care of the e-ink display, and
starts the mux with the config file `nmea.mux.gps.nmea-fwd.yaml`, provided [here](nmea.mux.gps.nmea-fwd.yaml).

Make sure the `/etc/rc.local` is executable.

Again, the system is now operational, and can be re-booted.

> _**Note**_: There are other ways to do the same. You invoke the starting script from `/etc/rc.local`...
> ```
> . . .
> pushd /home/pi/nmea-dist
>   ./start.all.sh SSD1306
> popd
> . . .
> exit 0
> ```
> The process will be started as `root`.

_**Warning**_: The data read from the GPS are logged into some log-files. Make sure you download and delete them from time to time...,
before they get too big (triggering the message "No space left on device"...). There is a Web page for that (in the embarked Web UI), called "Log Management".  
_**Note**_: For the log-files not to grow too big, we've excluded some strings from the log, see in the `yaml` config file:  
```yaml
sentence.filters: ~GGA,~GSV,~GSA
```
This excludes the sentences concerning the GPS satellites from the log files. They're still available in the cache tough, and can be displayed in some Web UI packaged in the archive we've generated.

#### To check if your GPS is working as expected...
You can use the [`find.port.sh`](../../NMEA-multiplexer/find.port.sh) script, to find the serial port name of your GPS, and then (assuming that the port name is `/dev/ttyACM0`):
```
$ stty -F /dev/ttyACM0 raw 4800 cs8 clocal
$ cat /dev/ttyACM0
```
or, if you want to see only some sentences, and log them into a file:
```
$ stty -F /dev/ttyACM0 raw 4800 cs8 clocal
$ cat /dev/ttyACM0 | grep -e "RMC" -e "GLL" -e "VTG" >> data.log
```

### 3D Printed enclosures
STL files available from another repo, [here](https://github.com/OlivierLD/3DPrinting/blob/master/OpenSCAD/RPiDevBoards/ProjectBoxRPiZeroBox.stl), and
[here](https://github.com/OlivierLD/3DPrinting/blob/master/OpenSCAD/RPiDevBoards/ProjectBoxRPiZeroBoxTop.stl), along with the `OpenSCAD` code to generate them.

|                                                 |                                          |
|:------------------------------------------------|:-----------------------------------------|
| ![One](./doc_resources/01.in.the.box.jpg)       | ![Two](./doc_resources/02.connected.jpg) | 
| In its box                                      | Connected (Power, GPS)                   |
| ![Three](./doc_resources/03.up.and.running.jpg) | ![Four](./doc_resources/04.closed.jpg)   | 
| Up and Running                                  | Closed                                   |
| ![Three](./doc_resources/hanging.01.jpeg)       | ![Four](./doc_resources/hanging.02.jpeg) | 
| Hanging (with brackets)                         | Hanging (with brackets)                  |
| ![Five](./doc_resources/01.phone.UI.jpg)        | ![Six](./doc_resources/02.phone.UI.jpg)  | 
| Phone UI (the pelican is the screen saver...)   | Phone UI                                 |
| ![SP](./doc_resources/solar.panel.png)          |                                          |
| Solar powered                                   |                                          |


- Other STL files, including a power bank, instead of an external power supply, can be found [here](https://github.com/OlivierLD/3DPrinting/blob/master/OpenSCAD/RPiDevBoards/NavStations/README.md).

_For the phone UI_: the phone is connected to the RPi's network, URL in the browser is <http://192.168.50.10:9999/zip/index.html>  
_Note_: The phone does _**not**_ need to have a SIM card.

Connected from [OpenCPN](https://opencpn.org/) through TCP, from a laptop:       
![Seven](./doc_resources/OpenCPN.png)

When a graphical user interface is needed, we use web pages. All you need 
to see them is a (recent) browser. No need to worry about the operating system of the client you use (Android, iPhone, etc), nor about the type of device (laptop, tablet, cell-phone, etc).
The Web pages presented (and packaged) here require absolutely _**NO**_ external framework.  
_**ALL**_ the graphical user-interfaces are provided as web pages (HTML5, ES6, CSS3). That means that if you have a browser
on the devices you want to use (laptops, tablets, cell-phones), there is absolutely _**NOTHING**_ else you need. Once you're connected on
the network emitted by the Raspberry Pi, you're good to go.

There is an `index.html`, accessible for example from `http://192.168.50.10:9999/zip/index.html`, that gathers
several examples you can use. This includes `admin` pages, and log files management as well.    
Again, those are only _examples_, intending to demonstrate what can be done.  
It also uses several WebComponents (a [W3C standard](https://www.w3.org/TR/components-intro/)), their source code is here too.  
Nothing carved in stone. And _this_ is Open Source. Everything is here, but nothing more. Feel free to contribute!

#### Chartless Maps
Among many others, we've introduced this concept of **Chartless Maps**.  
The idea is to prepare your own - light - cartography before leaving, with some dedicated UI. You can define
markers, borders, way-points, etc..., stored in some data files you can then refer to in the Mux's config.  
All this support proximity detection, waypoint calculation, and all this kind of things.  
The idea is to know where you are on this chartless map, and when a proximity is detected, then you go
back to your paper charts!

From a laptop, tablet, or cell-phone, Web UI (100% hosted on the Raspberry Pi):
![Eight](./doc_resources/chartless.track.png)  
Exiting &Eacute;tel

![Nine](./doc_resources/chartless.north.ria.png)  
North Ria (Etel)  

![Nine-Two](./doc_resources/chartless.north.ria.02.png)    
Pointe du Perche (Ria d'&Eacute;tel)  

![Nine-Three](./doc_resources/chartless.north.ria.03.png)
Same, with marker names

![Nine-Four](./doc_resources/groix.quiberon.png)
You can define all kind of borders, markers, way-points...

Chartless maps (borders, markers, waypoints, ...) can be dynamically managed from the Admin UI  
![Ten](./doc_resources/01.admin.png)

Once data have been logged, they can be merged and cleaned with scripts like `log.merge.deep.sh` and its neighbors, and `log.to.json.sh`...
Data can be re-played from several web UIs. See in `ROB/raspberry-sailor/MUX-implementations/MISCSamples/LeafLetAnalysis` for examples.

The web UI is customizable at will. Above is _examples_ of the ChartlessMap WebComponent.  
In case this is good enough for you, the e-ink screen can become optional.

And as soon as you have a configuration that fits your needs, do make a backup of your SD card... When you need it,
this is the kind of things you might regret not to have done. For the backup of your SD Card, use
a tool depending on the system you do the backup from, like [this one](https://forums.raspberrypi.com/viewtopic.php?t=324411) if you're on Mac.  
Also see [here](../../../HintsAndTips.md#backup--restore-sd-card).

It comes with many web components and examples.  
![From Space 01](./doc_resources/from.space.01.png)  

The two ones below have been added recently. Sailing at night, I was wondering 
"What is this star ahead of us?". Those components answer the question 😉.
![From Space 02](./doc_resources/from.space.02.png)  
![From Space 03](./doc_resources/from.space.03.png)    
![From Space 04](./doc_resources/from.space.04.png)

### REST Clients
Small boards that can be wifi-aware can connect to the network emitted by the Raspberry Pi (Huzzah, M5Stick, Arduino, etc, the list is long), using REST or other _standard_ protocols.

|                    Server                    |               M5Stick Client               |
|:--------------------------------------------:|:------------------------------------------:|
| ![Server](./doc_resources/SmallRESTNav.jpeg) | ![M5 Client](./doc_resources/M5Stick.jpeg) |

Details on those small boards can be found at <https://github.com/OlivierLD/small-boards/>.  
For the M5Stick featured above, see <https://github.com/OlivierLD/small-boards/tree/master/M5StickC>, and the code
itself is [here](https://github.com/OlivierLD/small-boards/blob/master/M5StickC/HttpClient/HttpClient.ino). That would give you an idea.  
The M5Stick is quite affordable (less than $10.00 in 2025), see [here](https://shop.m5stack.com/products/stick-c?variant=43982750843137).

### Consumption
Measured consumption for the config above (**with** an e-ink bonnet):   
> Between `0.18 A` and `0.24 A`

### Remote access
When [building the SD Card](#so-lets-go), you enabled `ssh`, this allows you to use `ssh` and `scp` from another machine connected on the same network (the one emitted by the Raspberry Pi).
```
$ ssh pi@192.168.50.10
```
Similarly, as already mentioned above, you can also use `VNC`.  
You need - using `sudo raspi-config` from the command line - to enable `VNC`, and make sure you boot to a graphical desktop (not to the command line).  
Once done, you can use a VNC-viewer from another machine, and see the Raspberry Pi's desktop !
![VNC](./doc_resources/VNCDesktop.png)

### Summary
So, you now have a system that starts at boot.    
The Raspberry Pi emits its own network, so you can connect to it from other machines or devices,
using `ssh`, `scp`, or just `http` and `tcp`.

> _Note_: There is a network, but _**no**_ Internet.  
> This is not Cloud Computing..., maybe more like "Flake" ❄️ Computing. Very low carbon footprint!
> The consumption of the setting described above is below ridiculous. I power mine with a solar panel, it's happy as a clam!  
> A power bank, or a USB Adapter in a 12v cigarette lighter do the job as well.

Current data are displayed on the e-ink screen (basic UI).  
It comes with a Web UI, to help you to manage the system, and/or visualize the data (using plain `http`, as mentioned above).  
It also broadcasts the data on `tcp`, port 7001, so other software can use them, like OpenCPN, SeaWi, etc.  
Data are logged into some files, so you can analyze, transform (to GPX, KML, etc) or replay them.

And as no one is going to sell your personal data behind your back, the Web UI does not require any cookie.

### A last comment
With this configuration, we have a multiplexer - written in Java - interacting with one or more sensors (like BME280, push buttons)
and actuators (like eInk or OLED screens). Technically, we have several servers - potentially written in different languages (Java, Python, C, etc).
As long as those languages can deal with standard protocols (like TCP, HTTP, etc), there is no problem.  
The screens in this case act like the displays you'd have on board, at the chart table or in the cockpit.
It's like those buses we are used to. The multiplexer makes the data circulate around the bus,
and the display is choosing what to show. It receives all the data, and knows what to display, and how.
> **_Note_**: An `nmea-cache-publisher` (used from the MUX to send data to the server(s) managing the actuators) can be seen as an **NMEA bus**.
> The full NMEA-cache would be sent to it, and it would decide what to do (to display) with it, based on a user's decision/action (taken here with button-clicks).  
> As far as I know, there is no standard for such a content. We use an arbitrary `json` structure here, examples are available all around.

#### Other configurations (list is not closed!)
Raspberry Pi Zero WH, with an OLED screen, 2 buttons, and a Lipo battery: 

|                                                    |                                                    |                                                    |
|:--------------------------------------------------:|:--------------------------------------------------:|:--------------------------------------------------:|
| ![In a box](./doc_resources/other.configs/01.jpeg) | ![In a box](./doc_resources/other.configs/02.jpeg) | ![In a box](./doc_resources/other.configs/03.jpeg) |
|                   Ready to start                   |                    Power on!                       |                  With the foam                     |

Raspberry Pi A+, with an OLED Screen, a BME280 (ATM pressure, Humidity, Air Temp), 2 buttons:

|                                                                |                                                                | 
|:--------------------------------------------------------------:|:--------------------------------------------------------------:|
| ![3D Printed enclosure](./doc_resources/other.configs/04.jpeg) | ![3D Printed enclosure](./doc_resources/other.configs/05.jpeg) |
|                           Ready...                             |                          En route !                            |

Notice on the configs above, that 2 push-buttons have been added. This was not necessary before, as the EInk screen we mentioned did indeed
have those 2 buttons. Some screens come with even more buttons, or joysticks.  
This actually triggers a very interesting question:
> _**Beside the screen**_, what is the minimal config for a user to be able to interact with a given software?  
> One button? Two buttons?

Buttons can support `click`, `double-click`, `long-click`...  
That would deserve some brainstorming, right? 🤪   
But that would not be wasted!

### One piece of advice...
Again, once you have a configuration that fits you, _**do make [<span style="color: red;">a backup</span>](https://thepihut.com/blogs/raspberry-pi-tutorials/17789160-backing-up-and-restoring-your-raspberry-pis-sd-card?srsltid=AfmBOoqPxn4JmszxSOqEG7-lB2B6rY9FW8wKbtpoHEMXh3QYbhHgK06S) of your SD Card**_ !   
This way, you can restore it in no time in case something goes wrong...

### Supplies, BOM
- [e-ink bonnet](https://www.adafruit.com/product/4687), $19.95 (Aug-2023)
- [Raspberry Pi Zero W](https://www.adafruit.com/product/3708), $16.00 (Aug-2023). This one has WiFi capabilities, it does not require an extra WiFi dongle.
- [GPS Dongle](https://www.amazon.com/HiLetgo-G-Mouse-GLONASS-Receiver-Windows/dp/B01MTU9KTF/ref=sr_1_3?keywords=usb+gps+dongle&qid=1691564294&sprefix=USB+GPS%2Caps%2C153&sr=8-3), $11.99 (Aug-2023)

The price of the config described here comes to $47.94.  

> _**Note**_: It could be even simpler - and cheaper. The e-ink bonnet is an option. 
> In any case, the system is logging data (in a file), forwarding them (on tcp), 
> and there is a Web interface available through http.  
> The Python part is not necessary if the e-ink screen is not in the picture.  
> Without the e-ink screen, **_the price comes down to $27.99_**.

Price of the wires and SD card is not included here. I know.  
But still 😜.

---