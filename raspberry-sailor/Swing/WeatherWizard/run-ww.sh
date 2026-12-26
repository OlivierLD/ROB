#!/bin/bash
cd "$(dirname $0)" || exit 1
CP=./build/libs/WeatherWizard-1.0-all.jar
# For user exits
CP=${CP}:../ww-user-exits/WW-UserExits/build/libs/WW-UserExits-1.0.jar
CP=${CP}:../ww-user-exits/WW-UserExits_II/build/libs/WW-UserExits_II-1.0.jar
CP=${CP}:../ww-user-exits/WW-UserExit_Dustlets/build/libs/WW-UserExit_Dustlets-1.0.jar
CP=${CP}:../ww-user-exits/WW-UserExit_CurrentDustlet/build/libs/WW-UserExit_CurrentDustlet-1.0.jar
CP=${CP}:../ww-user-exits/WW-UserExits_Processing/build/libs/WW-UserExits_Processing-1.0.jar
#
# For Processing (... WiP)
#
CP=${CP}:/Applications/Processing.v4.app/Contents/Java/core/library/core.jar
#
# Options:
# headless
# start.loop.at <- For default composite
# display.composite, default true
#
# Default L&F is Metal (unless enforced below)
#
LNF=
#
LNF="-Dkeep.system.lnf=true"  # Applied if -Dswing.defaultlaf is NOT here.
#
# System Specific
# LNF="-Dswing.defaultlaf=com.sun.java.swing.plaf.gtk.GTKLookAndFeel"
# LNF="-Dswing.defaultlaf=com.sun.java.swing.plaf.windows.WindowsLookAndFeel"
# Generic
# LNF="-Dswing.defaultlaf=javax.swing.plaf.metal.MetalLookAndFeel"
# LNF="-Dswing.defaultlaf=com.sun.java.swing.plaf.motif.MotifLookAndFeel"
#
LANG=
# LANG="-Duser.country=FR -Duser.language=fr"
#
OPT=
# OPT="${OPT} -Dswing.defaultlaf"
OPT="${OPT} -Dfix-wacky-values=true"  # See the code for details
DARWIN=$(uname -a | grep Darwin)
#
CMD=
if [[ "$DARWIN" != "" ]]; then
	echo Running on Mac
  # For Mac: -Xdock:name="Weather Wizard" ??
  # CMD="java -cp ${CP} ${LNF} ${LANG} ${OPT} -Xdock:name=\"Weather Wizard\" main.splash.Splasher"
  CMD="java -cp ${CP} ${LNF} ${LANG} ${OPT} main.splash.Splasher"
else
  CMD="java -cp ${CP} ${LNF} ${LANG} ${OPT} main.splash.Splasher"
fi
echo -e "Executing ${CMD}"
${CMD}