#!/bin/bash
#
# Move this to your $HOME directory, and modify the FOLDER_NAME variable below accordingly, if needed
# Compare to rpi.status.sh ;)
#
echo -e "All Raspberry Pi Models' description available at https://www.raspberrypi.org/products/"
echo -e ""
#
TINY=false
for ARG in "$@"; do
  echo -e "Managing prm ${ARG}"
  if [[ "${ARG}" == "--tiny:"* ]]; then
    TINY=${ARG#*:}
  fi
done
# echo -e "Tiny: ${TINY} ...!"
#
FOLDER_NAME=~/nmea-dist
ARCHIVE_NAME=${FOLDER_NAME}/build/libs/mux-all.jar
if [[ ! -f ${ARCHIVE_NAME} ]]; then
  echo -e "Oops !"
  ARCHIVE_NAME=$(basename $0)/build/libs/NMEA-multiplexer-basic-1.0-all.jar
fi
if [[ -f ${ARCHIVE_NAME} ]]; then
  echo -e "(Using jar ${ARCHIVE_NAME})"
  if [[ "${TINY}" == "true" ]]; then
    java -cp ${ARCHIVE_NAME} utils.SystemUtils --minimal --no-free-mem --tiny
  else
    java -cp ${ARCHIVE_NAME} utils.SystemUtils --minimal --no-free-mem # --tiny
  fi
fi
#
if [[ "${TINY}" != "true" ]]; then
  echo -e "-------------------------"
  echo -e "uname -m: $(uname -m)"
  echo -e "-------------------------"
  lscpu
  echo -e "-------------------------"
  echo -e "Architecture: $(getconf LONG_BIT) bits"
  echo -e "-------------------------"
  file /lib/systemd/systemd
  echo -e "-------------------------"
fi