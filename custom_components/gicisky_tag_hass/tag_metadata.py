import math
import logging
from enum import IntEnum

logger = logging.getLogger(__name__)

class ScreenResolution(IntEnum):
    W212_H104 = 0b000
    W128_H296 = 0b001
    W400_H300 = 0b010
    W640_H384 = 0b011

    def width(self):
        match self:
            case ScreenResolution.W212_H104:
                return 212
            case ScreenResolution.W128_H296:
                return 128
            case ScreenResolution.W400_H300:
                return 400
            case ScreenResolution.W640_H384:
                return 640

    def height(self):
        match self:
            case ScreenResolution.W212_H104:
                return 104
            case ScreenResolution.W128_H296:
                return 296 
            case ScreenResolution.W400_H300:
                return 300 
            case ScreenResolution.W640_H384:
                return 384 

class ScreenType(IntEnum):
    TFT   = 0b00
    EPA   = 0b01
    EPA_1 = 0b10

class ScreenColor(IntEnum):
    BW  = 0b00
    BWR = 0b01
    BWY = 0b10

class ImageType(IntEnum):
    DualMirror  = 0b0
    SingleImage = 0b1

class TagInfo:
    def __init__(self, address, data):
        self.address = address

        self.device_type = data[0] | data[4] << 8
        self.battery_voltage = float(data[1])/10 
        self.software_version = data[2]
        self.hardware_version = data[3]

        self.screen_resolution = ScreenResolution((self.device_type & 0b1110_0000) >> 5)
        self.screen_type = ScreenType((self.device_type & 0b0001_1000) >> 3)
        self.screen_color = ScreenColor((self.device_type & 0b0000_0110) >> 1)
        self.image_type = ImageType(self.device_type & 0b1)

    def __str__(self):
        return (
            f"Address: {self.address}, "
            f"Type: 0x{self.device_type:04x}, "
            f"Voltage: {self.battery_voltage:.1f} V, "
            f"Software Version: {self.software_version}, "
            f"Hardware Version: {self.hardware_version}, "
            f"Screen Resolution: {self.screen_resolution.width()}x{self.screen_resolution.height()}, "
            f"Screen Type: {self.screen_type._name_}, "
            f"Screen Color: {self.screen_color._name_}, "
            f"Image Type: {self.image_type._name_}"
        )
