#!/usr/bin/env python3
#
# REST and Web server.
# For a Weather Station.
#
# Static resources can be managed from an archive.
#
# Requires:
# ---------
# pip3 install http (already in python3.7+, no need to install it)
# https://learn.adafruit.com/adafruit-bme280-humidity-barometric-pressure-temperature-sensor-breakout/python-circuitpython-test
# Use a sudo pip3 install adafruit-circuitpython-bme280
#
# Provides REST access to the JSON data, try GET http://localhost:8080/bme280/data
# Acts as a sensor reader.
#
# For a REST Channel (Consumer), consider looking at GET /bme280/data
#
# Start it with
# $ python3 -u  <...>/REST_and_WEB_BME280_server.py --machine-name:$(hostname -I | awk '{ print $1 }') \
#                                                   --port:8080 \
#                                                   --verbose:true|false \
#                                                  [--address:0x76] \
#                                                  [--store-restore:true|false] \
#                                                  [--log-db:true|false] \
#                                                  [--db-option:REST|SQLITE|BOTH]
# --log-db depends on DB_OPTION variable below (hard-coded for now, REST or SQLITE, or BOTH). If REST, it pushes data to passe-coque.com weather DB.
#
# Note: Default I2C address for a BME280 is 0x77 (one the sensor is connected, do a "sudo i2cdetect -y 1")
# From some vendors (like AliBaba), it can sometime be 0x76, hence the --address: CLI parameter (see below).
#
import sys
# Redundant with PYTHONPATH...
sys.path.insert(0, "../../../../Java-TCP-Python/src/main/python/nmea")  # add Java-TCP-Python/src/main/python/nmea path to search list

import json
import signal
# import sys
import os
import traceback
import time
import math
import threading
import zipfile
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Dict
from datetime import datetime, timezone
import board
import busio
from adafruit_bme280 import basic as adafruit_bme280   # pip3 install adafruit-circuitpython-bme280
import sqlite3
import requests
import NMEABuilder       # local script. See PYTHONPATH..., or sys.path.insert above.

__version__ = "0.0.1"
__repo__ = "https://github.com/OlivierLD/ROB"

PATH_PREFIX: str = "/bme280"
STATIC_PATH_PREFIX: str = "/web"        # Whatever starts with /web is managed as static resource, from the 'web' folder. See below.
ZIPPED_PATH_PREFIX: str = "/zip"        # Whatever starts with /zip is managed as static resource IN A ZIP (web.zip by default). See below.

static_resources_folder: str = "web"    # Default location
static_zipped_resources_archive: str = "web.zip" # Default name

server_port: int = 8080
verbose: bool = False
machine_name: str = "127.0.0.1"
ADDRESS: int = 0x77     # Default. We've seen some 0x76... Hence this parameter.
STORE_RESTORE: bool = False
LOG_DB: bool = False
keep_reading_bme280: bool = True

MACHINE_NAME_PRM_PREFIX: str = "--machine-name:"
PORT_PRM_PREFIX: str = "--port:"
VERBOSE_PREFIX: str = "--verbose:"
ADDRESS_PREFIX: str = "--address:"
STORE_RESTORE_PREFIX: str = "--store-restore:"
LOG_DB_PREFIX: str = "--log-db:"
DB_OPTION_PREFIX: str = "--db-option:"

DB_OPTION: str = "REST"   # REST or SQLITE, or BOTH

keep_looping: bool = True
between_loops: int = 1            # 1 sec
between_big_loops: int = 15 * 60  # 15 minutes
between_db_loops: int = 15 * 60   # 15 minutes

sensor: adafruit_bme280.Adafruit_BME280_I2C

server_pid: int = os.getpid()  # Used to kill the process. Bam.

sample_data: Dict[str, str] = {  # Used for VIEW (and non-implemented) operations. Fallback.
    "1": "First",
    "2": "Second",
    "3": "Third",
    "4": "Fourth"
}

BINARY: str = "application/octet-stream"
TEXT_PLAIN: str = "text/plain"
TEXT_PLAIN_UTF8: str = "text/plain; charset=utf-8"
TEXT_PLAIN_ISO_8859: str = "text/plain; charset=ISO-8859-1"
TEXT_HTML: str = "text/html"
TEXT_XML: str = "text/xml"
APPLICATION_JSON: str = "application/json"
TEXT_JAVASCRIPT: str = "text/javascript"
TEXT_CSS: str = "text/css"
IMAGE_X_ICON: str = "image/x-icon"
IMAGE_PNG: str = "image/png"
IMAGE_GIF: str = "image/gif"
IMAGE_JPEG: str = "image/jpeg"
IMAGE_SVG_XML: str = "image/svg+xml"
APPLICATION_X_FONT_WOFF: str = "application/x-font-woff"
AUDIO_WAV: str = "audio/wav"
APPLICATION_PDF: str = "application/pdf"
APPLICATION_X_FONT_TTF: str = "application/x-font-ttf"
# ... and more to come, as needed!


def get_file_extension_os(url: str) -> str:
    _, file_extension = os.path.splitext(url)
    return file_extension


def get_mime_type(filename: str) -> str:
    extension = get_file_extension_os(filename)
    encoding: str = BINARY   # Default
    if extension.upper() == '.HTML':
        encoding = TEXT_HTML
    elif extension.upper() == '.CSS':
        encoding = TEXT_CSS
    elif extension.upper() == '.JS':
        encoding = TEXT_JAVASCRIPT
    elif extension.upper() == '.YAML':
        encoding = TEXT_PLAIN
    elif extension.upper() == '.XML':
        encoding = TEXT_XML
    elif extension.upper() == '.JSON':
        encoding = APPLICATION_JSON
    elif extension.upper() == '.JPG':
        encoding = IMAGE_JPEG
    elif extension.upper() == '.ICO':
        encoding = IMAGE_X_ICON
    elif extension.upper() == '.PNG':
        encoding = IMAGE_PNG
    elif extension.upper() == '.GIF':
        encoding = IMAGE_GIF
    elif extension.upper() == '.SVG':
        encoding = IMAGE_SVG_XML
    elif extension.upper() == '.WOFF':
        encoding = APPLICATION_X_FONT_WOFF
    elif extension.upper() == '.WAV':
        encoding = AUDIO_WAV
    elif extension.upper() == '.PDF':
        encoding = APPLICATION_PDF
    elif extension.upper() == '.TTF':
        encoding = APPLICATION_X_FONT_TTF

    return encoding


def is_binary(filename: str) -> bool:
    ext: str = get_file_extension_os(filename).upper()
    return ext == '.PNG' or ext == '.ICO' or ext == '.JPG' or ext == '.JPEG' or ext == '.GIF' or ext == '.PNG'  # and more to come


# Defining an HTTP request Handler class
class ServiceHandler(BaseHTTPRequestHandler):
    # sets basic headers for the server
    def _set_headers(self):
        self.send_response(200)
        self.send_header('Content-Type', APPLICATION_JSON)
        # reads the length of the Headers
        length = int(self.headers['Content-Length'])
        # reads the contents of the request
        content = self.rfile.read(length)
        temp = str(content).strip('b\'')
        self.end_headers()
        return temp

    # To silence the HTTP logger
    @staticmethod
    def log_message(fmt, *args):
        if verbose:
            print(fmt % args)
        return

    # GET Method Definition
    def do_GET(self):
        global verbose
        self.log_message("GET Methods")
        #
        full_path: str = self.path
        split = full_path.split('?')
        path = split[0]
        qs = None
        if len(split) > 1:
            qs = split[1]
        # The parameters into a map
        prm_map = {}
        if qs is not None:
            qs_prms = qs.split('&')
            for qs_prm in qs_prms:
                nv_pair = qs_prm.split('=')
                if len(nv_pair) == 2:
                    prm_map[nv_pair[0]] = nv_pair[1]
                else:
                    print("oops, no equal sign in {}".format(qs_prm))

        if path == PATH_PREFIX + "/data":
            oops: bool = False
            if verbose:
                print("JSON Array Value request")
            try:
                full_data: Dict[str, object] = {}
                full_data["instant"] = instant_data
                full_data["pressure-map"] = PRESSURE_MAP
                full_data["temperature-map"] = TEMPERATURE_MAP
                json_data: str = json.dumps(full_data)
                # defining all the headers
                self.send_response(200)
                # self.send_header('Content-Type', TEXT_PLAIN)
                self.send_header('Content-Type', APPLICATION_JSON)
                content_len = len(json_data)
                self.send_header('Content-Length', str(content_len))
                self.end_headers()
                self.wfile.write(json_data.encode())
            except Exception as exception:
                error = {"message": "{}".format(exception)}
                oops = True
                try:
                    self.wfile.write(json.dumps(error).encode())
                    self.send_response(500)
                except Exception as exception2:
                    oops = True
                    print("Error when sending error back to client (GET {}): {}".format(path, exception2))
            if oops:
                print("After error, end of GET /data")
        elif path == PATH_PREFIX + "/nmea-data":
            oops: bool = False
            if verbose:
                print("NMEA Value request")
            try:
                air_temperature: float = instant_data["temperature"]
                rel_humidity: float = instant_data["humidity"]
                pressure: float = instant_data["pressure"]
                dew_point: float = instant_data["dew-point"]
                abs_humidity: float = instant_data["abs-hum"]

                xdr_sentence: str = NMEABuilder.build_XDR({"value": rel_humidity,     "type": "HUMIDITY"},
                                                          {"value": air_temperature,  "type": "TEMPERATURE"},
                                                          {"value": dew_point,        "type": "TEMPERATURE", "extra": "DEWP"},
                                                          {"value": abs_humidity,     "type": "HUMIDITY",    "extra": "ABS-HUM"},
                                                          {"value": pressure / 1_000, "type": "PRESSURE_B"}) + NMEABuilder.NMEA_EOS
                print(f"Generated XDR: {xdr_sentence}")
                nmea_data: str = xdr_sentence

                # defining all the headers
                self.send_response(200)
                self.send_header('Content-Type', TEXT_PLAIN)
                # self.send_header('Content-Type', APPLICATION_JSON)
                content_len = len(nmea_data)
                self.send_header('Content-Length', str(content_len))
                self.end_headers()
                self.wfile.write(nmea_data.encode())
            except Exception as exception:
                error = {"message": "{}".format(exception)}
                oops = True
                try:
                    self.wfile.write(json.dumps(error).encode())
                    self.send_response(500)
                except Exception as exception2:
                    oops = True
                    print("Error when sending error back to client (GET {}): {}".format(path, exception2))
            if oops:
                print("After error, end of GET /nmea-data")
        elif path == PATH_PREFIX + "/nmea-data-2":
            oops: bool = False
            if verbose:
                print("BME280 NMEA-Value request (2)")
            try:
                air_temperature: float = instant_data["temperature"]
                rel_humidity: float = instant_data["humidity"]
                pressure: float = instant_data["pressure"]
                dew_point: float = instant_data["dew-point"]
                # abs_humidity: float = instant_data["abs-hum"]

                nmea_mta: str = NMEABuilder.build_MTA(air_temperature) + NMEABuilder.NMEA_EOS
                nmea_mmb: str = NMEABuilder.build_MMB(pressure) + NMEABuilder.NMEA_EOS
                nmea_xdr: str = NMEABuilder.build_XDR({"value": rel_humidity,     "type": "HUMIDITY"},
                                                      {"value": air_temperature,  "type": "TEMPERATURE"},
                                                      {"value": dew_point,        "type": "TEMPERATURE", "extra": "DEWP"},
                                                      {"value": pressure * 100,   "type": "PRESSURE_P"},
                                                      {"value": pressure / 1_000, "type": "PRESSURE_B"}) + NMEABuilder.NMEA_EOS
                json_nmea_data: Dict[str, str] = {
                    "01": nmea_mta,
                    "02": nmea_mmb,
                    "03": nmea_xdr
                }
                nmea_data = json.dumps(json_nmea_data)
                # defining all the headers
                self.send_response(200)
                self.send_header('Content-Type', APPLICATION_JSON)
                content_len = len(nmea_data)
                self.send_header('Content-Length', str(content_len))
                self.end_headers()
                self.wfile.write(nmea_data.encode())
            except Exception as exception:
                error = {"message": "{}".format(exception)}
                oops = True
                try:
                    self.wfile.write(json.dumps(error).encode())
                    self.send_response(500)
                except Exception as exception2:
                    oops = True
                    print("Error when sending error back to client (GET {}): {}".format(path, exception2))
            if oops:
                print("After error, end of GET /nmea-data-2")
        elif path == PATH_PREFIX + "/verbose":
            response = {
                "verbose": verbose
            }
            response_content = json.dumps(response).encode()
            self.send_response(200)
            # defining the response headers
            self.send_header('Content-Type', APPLICATION_JSON)
            content_len = len(response_content)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            self.wfile.write(response_content)
        elif path == PATH_PREFIX + "/oplist":
            # TODO Scan the code..., do not re-write it.
            response = {
                "oplist": [{
                        "path": PATH_PREFIX + "/oplist",
                        "verb": "GET",
                        "description": "Get the available operation list."
                    }, {
                        "path": PATH_PREFIX + "/exit",
                        "verb": "POST",
                        "description": "Careful: terminate the server process."
                    }, {
                        "path": PATH_PREFIX + "/verbose[?value=true|false]",
                        "verb": "POST",
                        "description": "Set verbose to true (default) or false."  # if no value parameter, then will set verbose to true.
                    }, {
                        "path": PATH_PREFIX + "/verbose",
                        "verb": "GET",
                        "description": "Get the verbose status, in JSON format."
                    }, {
                        "path": PATH_PREFIX + "/data",
                        "verb": "GET",
                        "description": "Get the JSON data, in JSON format."
                    }, {
                        "path": PATH_PREFIX + "/nmea-data",
                        "verb": "GET",
                        "description": "Get the pressure, rel humidity, dew-point, abs humidity data, in NMEA format."
                    }, {
                        "path": PATH_PREFIX + "/nmea-data-2",
                        "verb": "GET",
                        "description": "NMEA V2. Get the pressure, rel humidity, dew-point data, in NMEA format."
                    }, {
                        "path": PATH_PREFIX + "/write",
                        "verb": "PUT",
                        "description": "Write the JSON maps to files, in JSON format. 'pressure.json' and 'temperature.json'"
                    }]
            }
            response_content = json.dumps(response).encode()
            self.send_response(200)
            # defining the response headers
            self.send_header('Content-Type', APPLICATION_JSON)
            content_len = len(response_content)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            self.wfile.write(response_content)
        elif path.startswith(STATIC_PATH_PREFIX) or path.startswith(ZIPPED_PATH_PREFIX):
            from_archive: bool = path.startswith(ZIPPED_PATH_PREFIX)
            if verbose:
                if from_archive:
                    print(f"Static path: {path}")
                else:
                    print(f"Zipped path: {path}")
            static_resource: str = path[len(STATIC_PATH_PREFIX):] if not from_archive else path[len(ZIPPED_PATH_PREFIX):]

            if static_resource.endswith("/"):  # Assuming index.html
                static_resource += "index.html"
            if from_archive and static_resource.startswith("/"):
                static_resource = static_resource[1:]

            content_type: str = get_mime_type(static_resource)
            binary: bool = is_binary(static_resource)

            if verbose:
                origin: str = "web.zip" if from_archive else "web folder"
                print(f"Loading static resource [{static_resource}] from {origin}, binary: {binary}")

            # Content type based on file extension
            if not from_archive:
                if not binary:
                    with open(static_resources_folder + static_resource) as f:
                        content = f.read()
                else:
                    with open(static_resources_folder + static_resource, "rb") as image:
                        content = image.read()
                if verbose:
                    print(f"Content is a {type(content)}")
            else:
                z: zipfile.ZipFile = zipfile.ZipFile(static_zipped_resources_archive)
                file_in_zip: zipfile.ZipExtFile = z.open(static_resource, "r")  # TODO Manage an 'rb' ?
                # print(f"The zipped file is a {type(file_in_zip)}")
                content: bytes = file_in_zip.read()

            if verbose:
                print(f"Data type: {type(content)}, content:\n{content}")
            self.send_response(200)
            # defining the response headers
            self.send_header('Content-Type', content_type)
            content_len = len(content)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            if not binary:
                if from_archive:
                    self.wfile.write(content)
                else:
                    self.wfile.write(content.encode('utf-8'))
            else:
                self.wfile.write(content)
        else:
            if verbose:
                print("GET on {} not managed".format(self.path))
            error = "NOT FOUND!"
            self.send_response(400)
            self.send_header('Content-Type', TEXT_PLAIN)
            content_len = len(error)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            self.wfile.write(bytes(error, 'utf-8'))

    # VIEW method definition. Uncommon...
    def do_VIEW(self):
        global verbose
        # dict var. for pretty print
        display = {}
        temp = self._set_headers()
        # check if the key is present in the sample_data dictionary
        if temp in sample_data:
            display[temp] = sample_data[temp]
            # print the keys required from the json file
            self.wfile.write(json.dumps(display).encode())
        else:
            error = "{} Not found in sample_data\n".format(temp)
            self.send_response(404)
            self.send_header('Content-Type', TEXT_PLAIN)
            content_len = len(error)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            self.wfile.write(bytes(error, 'utf-8'))

    # POST method definition, create
    def do_POST(self):
        global verbose
        if verbose:
            print("POST request, {}".format(self.path))
        if self.path.startswith(PATH_PREFIX + "/exit"):
            print(">>>>> Server received POST /exit")
            # content_len: int = int(self.headers.get('Content-Length'))
            # post_body = self.rfile.read(content_len).decode('utf-8')
            # if verbose:
            #    print("Content: {}".format(post_body))
            response = {"status": "OK"}
            response_content = json.dumps(response).encode()
            self.send_response(201)
            self.send_header('Content-Type', APPLICATION_JSON)
            content_len = len(response_content)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            self.wfile.write(response_content)
            time.sleep(2)  # Wait for response to be received
            print(f">>> Killing Server process ({server_pid}).")
            os.kill(server_pid, signal.SIGKILL)
        elif self.path.startswith(PATH_PREFIX + "/verbose"):
            print(">>>>> Server received POST /verbose")
            # Find true or false
            full_path: str = self.path
            status: str = 'true'  # Default value
            two_parts: list = full_path.split("?")
            if len(two_parts) > 1: # ie if there is query string
                query_string = two_parts[1]
                # print(f"Full QueryString: {query_string}")
                qs_params: list = query_string.split('&')
                # Look for a 'value'
                for qs_prm in qs_params:
                    # print(f"Managing {qs_prm}")
                    nv_pair = qs_prm.split('=')
                    if len(nv_pair) == 2:
                        # print(f"We have {nv_pair[0]} = {nv_pair[1]}")
                        if nv_pair[0] == 'value':
                            if nv_pair[1] != 'true' and nv_pair[1] != 'false':
                                print(f"Unsupported value {nv_pair[1]} for 'value' parameter. Defaulting to 'true'")
                            else:
                                status = nv_pair[1]
                        else:
                            print(f"Unsupported parameter named {nv_pair[0]}")
                    else:
                        print("oops, no equal sign in {}".format(qs_prm))
            print(f"Setting verbose: {status}")
            verbose = (status == 'true')

            response = {"status": "OK"}
            response_content = json.dumps(response).encode()
            self.send_response(201)
            self.send_header('Content-Type', APPLICATION_JSON)
            content_len = len(response_content)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            self.wfile.write(response_content)
        else:
            print("POST on {} not managed".format(self.path))
            error = "NOT FOUND!"
            self.send_response(404)
            self.send_header('Content-Type', TEXT_PLAIN)
            content_len = len(error)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            self.wfile.write(bytes(error, 'utf-8'))

    # PUT method Definition, update
    def do_PUT(self):
        global verbose
        if verbose:
            print("PUT request, {}".format(self.path))
        if self.path.startswith(PATH_PREFIX + "/write"):
            try:
                print("Write the maps on file system.")
                with open('pressure.json', 'w') as f:
                    json.dump(PRESSURE_MAP, f)
                with open('temperature.json', 'w') as f:
                    json.dump(TEMPERATURE_MAP, f)
                response = {"status": "OK"}
                response_content = json.dumps(response).encode()
                self.send_response(201)
                self.send_header('Content-Type', APPLICATION_JSON)
                content_len = len(response_content)
                self.send_header('Content-Length', str(content_len))
                self.end_headers()
                self.wfile.write(response_content)
            except Exception as exception:
                response = {"status": "{}".format(exception)}
                response_content = json.dumps(response).encode()
                self.send_response(401)
                self.send_header('Content-Type', APPLICATION_JSON)
                content_len = len(response_content)
                self.send_header('Content-Length', str(content_len))
                self.end_headers()
                self.wfile.write(response_content)
        else:
            print("PUT on {} not managed".format(self.path))
            error = "NOT FOUND!"
            self.send_response(404)
            self.send_header('Content-Type', TEXT_PLAIN)
            content_len = len(error)
            self.send_header('Content-Length', str(content_len))
            self.end_headers()
            self.wfile.write(bytes(error, 'utf-8'))

    # DELETE method definition
    def do_DELETE(self):
        global verbose
        if verbose:
            print("DELETE on {} not managed".format(self.path))
        error = "NOT FOUND!"
        self.send_response(400)
        self.send_header('Content-Type', TEXT_PLAIN)
        content_len = len(error)
        self.send_header('Content-Length', str(content_len))
        self.end_headers()
        self.wfile.write(bytes(error, 'utf-8'))


PRESSURE_MAP: Dict[str, float] = {}
TEMPERATURE_MAP: Dict[str, float] = {}

MAP_MAX_LENGTH: int = 672  # 672 * 15 minutes: 7 days
instant_data: Dict[str, float] = {}


def dew_point_temperature(hum: float, temp: float) -> float:
    c1: float = 6.10780
    c2: float = 17.08085 if (temp > 0) else 17.84362
    c3: float = 234.175 if (temp > 0) else 245.425

    pz: float = c1 * math.exp((c2 * temp) / (c3 + temp))
    pd: float = pz * (hum / 100)

    dew_point_temp: float = (- math.log(pd / c1) * c3) / (math.log(pd / c1) - c2)

    return dew_point_temp


# See https://carnotcycle.wordpress.com/2012/08/04/how-to-convert-relative-humidity-to-absolute-humidity/
# Absolute Humidity (grams/m3) = (6.112 × e^[(17.67 × T)/(T+243.5)] × rh × 2.1674) / (273.15+T)
def absolute_humidity(temp: float, rh: float) -> float:
    ah: float = (6.112 * math.exp((17.67 * temp) / (temp + 243.5 )) * rh * 2.1674) / (273.15 + temp)
    return ah;


# THE long storage data producer. To be customized...
def long_storage_data(dummy_prm: str) -> None:
    global keep_looping
    global keep_reading_bme280
    global between_loops
    global verbose
    # global DATA_ARRAY
    global MAP_MAX_LENGTH

    print(f"Long Storage thread")
    ping: int = 0
    while keep_looping:
        if ping % between_big_loops == 0:
            ping = 0  # Reset counter, to avoid overflow
            # Generating data
            utc_ms = datetime.now(timezone.utc).timestamp() * 1_000  # System "UTC epoch" in ms
            dt_object = datetime.fromtimestamp(utc_ms / 1_000, tz=timezone.utc)  # <- Aha !!
            # Duration: YYYY-MM-DDTHH:MI:SS.sss
            # duration_date_time: str = dt_object.strftime("%H%M%S.00,%d,%m,%Y")
            duration_date_time: str = dt_object.strftime("%Y-%m-%dT%H:%M:%S")
            if keep_reading_bme280:
                # 1 - Pressure
                all_good: bool = True
                try:
                    pressure_data: float = instant_data["pressure"]
                    if verbose:
                        print(f"New element {{ 'key':{duration_date_time}, 'value':{pressure_data} }}")
                    data: Dict = {}
                    data[duration_date_time] = pressure_data
                    PRESSURE_MAP.update(data)
                    # Trim if too long
                    while len(PRESSURE_MAP) > MAP_MAX_LENGTH:
                        key: str = list(PRESSURE_MAP.keys())[0]
                        if verbose:
                            print(f"Dropping {key}, {PRESSURE_MAP.get(key)}")
                        PRESSURE_MAP.pop(key)
                except KeyError as key_error:
                    print(f"1 - Oops: no {key_error} yet...")
                    all_good = False
                # 2 - Temperature
                try:
                    temperature_data: float = instant_data["temperature"]
                    if verbose:
                        print(f"New element {{ 'key':{duration_date_time}, 'value':{temperature_data} }}")
                    # data: Dict = {}
                    data[duration_date_time] = temperature_data
                    TEMPERATURE_MAP.update(data)
                    # Trim if too long
                    while len(TEMPERATURE_MAP) > MAP_MAX_LENGTH:
                        key: str = list(TEMPERATURE_MAP.keys())[0]
                        if verbose:
                            print(f"Dropping {key}, {TEMPERATURE_MAP.get(key)}")
                        TEMPERATURE_MAP.pop(key)
                except KeyError as key_error:
                    print(f"2 - Oops: no {key_error} yet...")
                    all_good = False
            else:
                if verbose:
                    print("Not reading sensors anymore...")
        if all_good:
            ping += 1
            if verbose:
                print(f"\t=> ping {ping}/{between_big_loops}")
        if verbose:
            print(f"\t(Big Loop) Sleeping between loops for {between_loops} sec.")
        time.sleep(between_loops)  # Wait between loops
    print("\tDone with long storage data thread")


# DB or REST Thread. Requires the DB to exist, and types to be initialized.
def db_writer(dummy_prm: str) -> None:
    global keep_looping
    global between_loops
    global verbose
    global DB_OPTION

    print(f"Starting DB thread\n")
    ping: int = 0
    while keep_looping:
        if ping % between_db_loops == 0:
            ping = 0  # Reset counter, to avoid overflow
            # Generating data
            all_good: bool = True
            try:
                prmsl: float = instant_data["pressure"]
                at: float = instant_data["temperature"]
                rh: float = instant_data["humidity"]
                dp: float = instant_data["dew-point"]
                ah: float = instant_data["abs-hum"]

                if DB_OPTION == "SQLITE" or DB_OPTION == "BOTH":   # SQLite option
                    # DB Connection
                    con: sqlite3.Connection = sqlite3.connect("weather.db")
                    cur: sqlite3.Cursor = con.cursor()

                    sql_stmt_1: str = f'insert into WEATHER_DATA (type, data_date, value) VALUES ("PRMSL", datetime("now"), {prmsl});'
                    sql_stmt_2: str = f'insert into WEATHER_DATA (type, data_date, value) VALUES ("AT", datetime("now"), {at});'
                    sql_stmt_3: str = f'insert into WEATHER_DATA (type, data_date, value) VALUES ("RH", datetime("now"), {rh});'
                    sql_stmt_4: str = f'insert into WEATHER_DATA (type, data_date, value) VALUES ("DEW-P", datetime("now"), {dp});'
                    sql_stmt_5: str = f'insert into WEATHER_DATA (type, data_date, value) VALUES ("AH", datetime("now"), {ah});'

                    try:
                        cur.execute(sql_stmt_1)
                        cur.execute(sql_stmt_2)
                        cur.execute(sql_stmt_3)
                        cur.execute(sql_stmt_4)
                        cur.execute(sql_stmt_5)
                    except sqlite3.OperationalError as DBException:
                        print(f">> Oops: {DBException}")
                        all_good = False
                    except Exception as exception:
                        print(f"Exception {type(exception)} : {exception}")
                        all_good = False
                    con.commit()
                    con.close()
                if DB_OPTION == "REST" or DB_OPTION == "BOTH":  # Push to Passe-Coque DB, through REST
                    api_url: str = "http://passe-coque.com/tech.and.nav/weather.php/weather.php"

                    payload = [
                        {"type": "PRMSL", "value": prmsl},
                        {"type": "AT", "value": at},
                        {"type": "RH", "value": rh},
                        {"type": "DEW-P", "value": dp},
                        {"type": "AH", "value": ah}
                    ]
                    headers = {"Content-Type": "application/json"}
                    for oneline in payload:
                        try:
                            response = requests.post(api_url, data=json.dumps(oneline), headers=headers)
                            status = response.status_code
                            returned = response.json()
                            if (verbose):
                                print(f"Status: {status}")
                                print(f"Returned: {returned}")
                        except Exception as ex:
                            print(f"3 - Oops: REST exception ({type(ex)}) {ex}, stopping requesting it.")
                            if DB_OPTION == "BOTH":
                                DB_OPTION == "SQLITE"
                            else:
                                DB_OPTION = "NONE"
                            all_good = False
                    # That's it.

            except KeyError as key_error:
                print(f"4 - Oops: no {key_error} yet...")
                all_good = False
        if all_good:
            ping += 1
            if verbose:
                print(f"\t=> ping {ping}/{between_db_loops}")
        if verbose:
            print(f"\t(DB Loop) Sleeping between loops for {between_loops} sec.")
        time.sleep(between_loops)  # Wait between loops
    print("\tDone with DB data thread")


# Reads the BME280. Called in a thread. See between_loops
def produce_data(dummy_prm: str) -> None:
    global verbose
    global between_loops
    global keep_looping
    global keep_reading_bme280
    global sensor

    while keep_looping and keep_reading_bme280:
        if sensor is not None:
            temperature: float = sensor.temperature  # Celsius
            humidity: float = sensor.relative_humidity  # %
            pressure: float = sensor.pressure  # hPa
            dpt: float = dew_point_temperature(humidity, temperature) # Celsius
            ah: float = absolute_humidity(temperature, humidity)  # g / m3
        else:
            print("\nNo BME280 was found, no data available. Exiting sensor loop.")
            keep_reading_bme280 = False

        try:
            # Send to the client
            if sensor is not None:
                data: Dict = {}
                data["temperature"] = temperature
                data["humidity"] = humidity
                data["pressure"] = pressure
                data["dew-point"] = dpt
                data["abs-hum"] = ah
                instant_data.update(data)
            if verbose:
                print(f"\t(Instant loop) Sleeping between loops for {between_loops} sec. Data is {json.dumps(instant_data)}")
            time.sleep(between_loops)  # Wait between loops
        except Exception as ex:
            print("Oops!...")
            traceback.print_exc(file=sys.stdout)
            break  # Client disconnected
    print(f"Exiting data producer thread.\nClosing.\n--------")


if len(sys.argv) > 0:  # Script name + X args
    for arg in sys.argv:
        if arg[:len(MACHINE_NAME_PRM_PREFIX)] == MACHINE_NAME_PRM_PREFIX:
            machine_name = arg[len(MACHINE_NAME_PRM_PREFIX):]
        if arg[:len(PORT_PRM_PREFIX)] == PORT_PRM_PREFIX:
            server_port = int(arg[len(PORT_PRM_PREFIX):])
        if arg[:len(VERBOSE_PREFIX)] == VERBOSE_PREFIX:
            verbose = (arg[len(VERBOSE_PREFIX):].lower() == "true")
        if arg[:len(ADDRESS_PREFIX)] == ADDRESS_PREFIX:
            ADDRESS = int(arg[len(ADDRESS_PREFIX):], 16)  # Expect hex number
        if arg[:len(STORE_RESTORE_PREFIX)] == STORE_RESTORE_PREFIX:
            STORE_RESTORE = (arg[len(STORE_RESTORE_PREFIX):].lower() == "true")
        if arg[:len(LOG_DB_PREFIX)] == LOG_DB_PREFIX:
            LOG_DB = (arg[len(LOG_DB_PREFIX):].lower() == "true")
        if arg[:len(DB_OPTION_PREFIX)] == DB_OPTION_PREFIX:
            DB_OPTION = arg[len(DB_OPTION_PREFIX):]

if verbose:
    print("-- Received from the command line: --")
    for arg in sys.argv:
        print(f"{arg}")
    print("-------------------------------------")

i2c: busio.I2C = board.I2C()  # uses board.SCL and board.SDA
try:
    # Sensor I2C address may change..., address=0x76
    sensor = adafruit_bme280.Adafruit_BME280_I2C(i2c, address=ADDRESS)
    sensor.sea_level_pressure = 1013.25  # Depends on your location
    if verbose:
        print("BME280 was found and initialized...")
except:
    print("No BME280 was found...")
    sensor = None

if STORE_RESTORE:  # Read previous maps from the file system
    print("Loading previous data...")
    try:
        # Pressure
        f = open('pressure.json')
        PRESSURE_MAP = json.load(f)
        f.close()
        # Temperature
        f = open('temperature.json')
        TEMPERATURE_MAP = json.load(f)
        f.close()
    except Exception as oops:
        print(f"5 - Oops: {oops}")

# Start data thread
if True:
    long_storage_thread: threading.Thread = \
                    threading.Thread(target=long_storage_data, args=("Parameter...",))  # Long Storage Producer
    # print(f"Thread is a {type(client_thread)}")
    long_storage_thread.daemon = True  # Dies on exit
    long_storage_thread.start()

if LOG_DB:
    print("\nStarting DB thread")
    db_thread: threading.Thread = \
                    threading.Thread(target=db_writer, args=("Parameter...",))  # DB Storage Producer
    # print(f"Thread is a {type(client_thread)}")
    db_thread.daemon = True  # Dies on exit
    db_thread.start()

data_thread: threading.Thread = \
                threading.Thread(target=produce_data, args=("Parameter...",))  # Data Producer
# print(f"Thread is a {type(client_thread)}")
data_thread.daemon = True  # Dies on exit
data_thread.start()

# Server Initialization
port_number: int = server_port
print("\nStarting server {} on port {}".format(machine_name, port_number))
server = HTTPServer((machine_name, port_number), ServiceHandler)
#
print("Try curl -X GET http://{}:{}{}/oplist".format(machine_name, port_number, PATH_PREFIX))
print(" or curl -v -X VIEW http://{}:{}{} -H \"Content-Length: 1\" -d \"1\"".format(machine_name, port_number, PATH_PREFIX))
#
try:
    server.serve_forever()
except KeyboardInterrupt:
    if STORE_RESTORE:
        try:
            with open('pressure.json', 'w') as f:
                json.dump(PRESSURE_MAP, f)
            with open('temperature.json', 'w') as f:
                json.dump(TEMPERATURE_MAP, f)
        except Exception as exception:
            print("Error message {}".format(exception))
    keep_looping = False
    print("\n\t\tUser interrupted (server.serve), exiting...")
    time.sleep(between_loops * 2)
    print("\n\t\tOver and out!")

print("Done with REST and Web server. Bye!")