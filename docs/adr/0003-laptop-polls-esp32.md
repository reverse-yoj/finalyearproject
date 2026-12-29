# The laptop asks the ESP32 whether the button was pressed

The ESP32 could call the laptop when the nurse presses the button, but Windows Firewall usually blocks incoming connections and the laptop's address can change. So the laptop checks `/status` on the ESP32 once a second during an Alert. The cost is up to about one second of delay.
