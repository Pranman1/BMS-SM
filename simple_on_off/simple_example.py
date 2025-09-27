from simple_bms import BMS, BMSVisualizer
import time
import threading

def run_bms(bms):
    """Run BMS updates in a separate thread"""
    while True:
        bms.update()
        time.sleep(0.1)

# Create BMS and start update thread
bms = BMS()
thread = threading.Thread(target=run_bms, args=(bms,), daemon=True)
thread.start()

# Create and show visualizer
viz = BMSVisualizer(bms)

# Schedule some state changes
def toggle_power():
    time.sleep(1)  # Wait 1 second before starting
    print("\nToggling power ON")
    bms.data.power_switch = True
    time.sleep(2)  # Stay ON for 2 seconds
    print("Toggling power OFF")
    bms.data.power_switch = False
    time.sleep(1)  # Stay OFF for 1 second
    print("Toggling power ON")
    bms.data.power_switch = True

# Run power toggles in separate thread
toggle_thread = threading.Thread(target=toggle_power, daemon=True)
toggle_thread.start()

# Show visualization (this will block until window is closed)
viz.show()
