# Hardware mapping (example only; confirm your ESP32 board pinout)
| Component | ESP32 pin / interface |
|---|---|
| PIR OUT | GPIO 27 |
| DHT11 DATA | GPIO 4 |
| LDR analog output | GPIO 34 |
| Light relay IN | GPIO 25 |
| Fan relay IN | GPIO 26 |
| INA219 | I2C SDA 21, SCL 22 |
| LCD I2C (if fitted) | Shared I2C bus, address depends on module |

LCD is not currently read by the web application; it can be added to firmware to show local readings. INA219 measures low-voltage DC. Do not use it to measure mains AC. Use isolated, certified AC metering equipment for mains circuits. Relay module logic levels and active-high/active-low behavior vary; verify before connecting loads.
