from simulator import BMSSimulator
from bms_states import DriveMode



sim = BMSSimulator()

def start_car():
    pass
def accelerate():
    pass
def brake():
    pass
def charge(sim: BMSSimulator):
    sim.bms.SOC = 0.0
    sim.add_event(0.0, "cell_voltages", [2.5] * 10)
    sim.add_event(0.0, "cell_temperatures", [25.0] * 10)
    sim.add_event(1.0, "charger_connected", True)
    sim.add_event(1.0, "pack_current", -15.0)
def fast_charge(sim: BMSSimulator):
    sim.bms.SOC = 0.0
    sim.bms.data.speed_charging = True
    sim.add_event(0.0, "cell_voltages", [2.5] * 10)
    sim.add_event(0.0, "cell_temperatures", [25.0] * 10)
    sim.add_event(1.0, "charger_connected", True)
    sim.add_event(1.0, "pack_current", -15.0)
 
 





# sim.add_event(0.1, "cell_voltages", [3.80] * 10)
# sim.add_event(0.1, "cell_temperatures", [25.0] * 10)



# sim.add_event(1, "glv_switch", True)
# sim.add_event(1, "trac_switch", True)
# sim.add_event(4, "brake_pedal_pressed", True)
# sim.add_event(6, "ready_to_drive_button_pressed", True)                                                                         
# sim.add_event(6, "brake_pedal_pressed", False)
# sim.add_event(6.5, "pack_current", 50.0)
# sim.add_event(9.0, "pack_current", -15.0)
# sim.add_event(16, "drive_mode_selection", DriveMode.ENDURANCE)

charge(sim)
print("Starting simulation...")
sim.run(1800.0) 
