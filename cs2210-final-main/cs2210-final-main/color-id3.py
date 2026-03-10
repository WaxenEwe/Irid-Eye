#!/usr/bin/python3
#Original code by Whadda https://github.com/WhaddaMakers/RPi-colour-checker-tutorial
import RPi.GPIO as GPIO
from time import sleep
import time
import colorsys
import os
from PIL import Image, ImageDraw, ImageFont
import argparse

# Command-line argument for OLED screen
parser = argparse.ArgumentParser(prog='color-id3', description='Determine and display color from TCS3200 color sensor')
parser.add_argument('--OLED', help='Add if OLED screen is installed', action='store_true', default=False)
args = parser.parse_args()
OLED_SCREEN_INSTALLED = args.OLED

if OLED_SCREEN_INSTALLED:
    import adafruit_ssd1306
    # import sh1107
    from board import SCL, SDA
    import busio

GPIO.setmode(GPIO.BCM) # Using BCM format for OLED Module

# Pin configuration
NUM_CYCLES = 10
# Pin connections
S0 = 5      # S0 colour sensor
S1 = 5      # S1 colour sensor
S2 = 13     # 20 colour sensor
S3 = 19     # S3 colour sensor
Out = 26    # Out colour sensor
Button = 20 # Button

if OLED_SCREEN_INSTALLED:
    i2c = busio.I2C(SCL, SDA)
    oled = adafruit_ssd1306.SSD1306_I2C(128, 64, i2c)
    oled.fill(0)

# GPIO setup
GPIO.setup(S0, GPIO.OUT)
GPIO.setup(S1, GPIO.OUT)
GPIO.setup(S2, GPIO.OUT)
GPIO.setup(S3, GPIO.OUT)
GPIO.setup(Out, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(Button, GPIO.IN, pull_up_down=GPIO.PUD_UP)

# Color reading setup
pin_reading_seq = [[GPIO.LOW, GPIO.LOW], [GPIO.HIGH, GPIO.HIGH], [GPIO.LOW, GPIO.HIGH], [GPIO.HIGH, GPIO.LOW]]
RGBW = [0, 0, 0, 0]
GPIO.output(S0, GPIO.LOW)
GPIO.output(S1, GPIO.HIGH)

if OLED_SCREEN_INSTALLED:
    # Show Raspberry Pi Logo on OLED screen for 1 sec
    image = Image.open("RPI.bmp") 
    oled.image(image)
    oled.show()
    sleep(1)
    ##################################################

    oled.fill(0) # fill the screen with 0's (clear screen)
    ##################################################


    # Open a new blank image and draw object to later draw tex and shapes on
    image = Image.new("1", (oled.width, oled.height))
    draw = ImageDraw.Draw(image)
    #########################################################################

    oled.fill(0) # fill the screen with 0's (clear screen)

    # Load a font in 2 different sizes.
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 10)
    font2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)

    # Draw the text that doesn't need updating
    draw.text((0, 0), "Red: ", font=font, fill=255, align="right")
    draw.text((0, 10), "Green: ", font=font, fill=255, align="right")
    draw.text((0, 20), "Blue: ", font=font, fill=255, align="right")


    draw.text((70, 0), "Hue: ", font=font, fill=255, align="right")
    draw.text((70, 10), "Sat.: ", font=font, fill=255, align="right")
    draw.text((70, 20), "Value: ", font=font, fill=255, align="right")
    ##################################################################

    draw.line((64, 0, 64, 32), width=1, fill=255)  # draw vertical seperation line
    draw.line((0, 32, 127, 32), width=1, fill=255) # draw horizontal seperation line

    # Update image on OLED
    oled.image(image)
    oled.show()
    ######################

def write_hex_to_file(color_str, hex_val):
    with open("color_data.txt", "a") as file:
        file.write(f"Color: {color_str}, Hex Color: #{hex_val}\n")

def read_color():
    for idx, pin_states in enumerate(pin_reading_seq):
        GPIO.output(S2, pin_states[0])
        GPIO.output(S3, pin_states[1])
        time.sleep(0.01)
        start = time.time()
        for _ in range(NUM_CYCLES):
            GPIO.wait_for_edge(Out, GPIO.FALLING)
        duration = time.time() - start
        RGBW[idx] = ((NUM_CYCLES / duration) / 10000) * 255

    # Normalize RGB values
    RGBW[0], RGBW[1], RGBW[2] = [RGBW[i] / RGBW[3] for i in range(3)]
    HSV_val = colorsys.rgb_to_hsv(RGBW[0], RGBW[1], RGBW[2])
    hue_deg = round(HSV_val[0] * 360)
    sat_perc = round(HSV_val[1] * 100)
    color_str = ""

    if sat_perc < 35:
        color_str = "Black/Dark"
    elif 0 <= hue_deg <= 10 or hue_deg >= 357:
        color_str = "RED"
    elif 11 <= hue_deg <= 40:
        color_str = "ORANGE"
    elif 41 <= hue_deg <= 80:
        color_str = "YELLOW"
    elif 81 <= hue_deg <= 160:
        color_str = "GREEN"
    elif 161 <= hue_deg <= 270:
        color_str = "BLUE"
    elif 271 <= hue_deg <= 330:
        color_str = "PURPLE"
    elif 331 <= hue_deg <= 356:
        color_str = "PINK"
    else:
        color_str = "No valid color detected"

    # Save hue in hexadecimal
    hex_val = "%02X%02X%02X" % (round(int(RGBW[0]*255)), round(int(RGBW[1]*255)), round(int(RGBW[2]*255)))
    write_hex_to_file(color_str, hex_val)
    return color_str, HSV_val, hex_val

try:
    print("\nPush button to get color info\n")
    while True:
        color_str, hue_deg, hex_val = read_color()
        if GPIO.input(Button) == GPIO.LOW:
            print(f"Detected color: {color_str}, @ #{hex_val}")
            print(f"Hue: {hue_deg}")
            print(f"\n")
            print("=================\n")            

        time.sleep(0.5)  # Debounce the button
except KeyboardInterrupt:
    print("Exiting program.")
finally:
    GPIO.cleanup()
