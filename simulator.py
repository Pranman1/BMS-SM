from dataclasses import dataclass
from typing import List
import time
from bms import BMS
from bms_states import BMSState
import random


@dataclass
class ScheduledEvent:
    time: float  # When my thing hapens
    param: str   # Which param in datato change
    value: any   # New value


def update_soc(bms: BMS):
    if bms.current_state == BMSState.REGEN:
        change_in_charge = (bms.data.pack_current * bms.update_interval)/2000
        change_in_soc = change_in_charge
        bms.SOC -= change_in_soc

        bms.SOC = min(bms.SOC, 1)
        bms.SOC = max(bms.SOC, 0)
    
    elif bms.current_state == BMSState.BULK_CHARGE or bms.current_state == BMSState.SATURATION_CHARGE:
        change_in_charge = (bms.data.pack_current * bms.update_interval)/2000
        change_in_soc = change_in_charge
        bms.SOC -= change_in_soc

        bms.SOC = min(bms.SOC, 1)
        bms.SOC = max(bms.SOC, 0)
    
    else:
        if bms.data.pack_current > 0:
            change_in_charge = (bms.data.pack_current * bms.update_interval)/2000
            change_in_soc = change_in_charge
            bms.SOC -= change_in_soc

            bms.SOC = min(bms.SOC, 1)
            bms.SOC = max(bms.SOC, 0)

    

def update_voltage(bms: BMS):
    if bms.current_state == BMSState.BULK_CHARGE or bms.current_state == BMSState.SATURATION_CHARGE:
        for i in range(len(bms.data.cell_voltages)):
            deviation = random.uniform(0.00, +0.05)
            bms.data.cell_voltages[i] = min(2.5 + (bms.SOC * (4.2-2.5)) + deviation, 4.2)
    elif bms.current_state == BMSState.PRECHARGING or bms.current_state == BMSState.ENERGIZED or bms.current_state == BMSState.STANDARD_DRIVE or bms.current_state == BMSState.ENDURANCE_DRIVE or bms.current_state == BMSState.QUALIFYING_DRIVE:
        for i in range(len(bms.data.cell_voltages)):
            deviation = random.uniform(-0.05, +0.05)
            bms.data.cell_voltages[i] = 2.5 + (bms.SOC * (4.2-2.5)) + deviation
    else:
        for i in range(len(bms.data.cell_voltages)):
            bms.data.cell_voltages[i] = 2.5 + (bms.SOC * (4.2-2.5))

   
def update_cell_temperatures(bms: BMS):
    ROOM_TEMP = 25.0
    PROPORTIONAL_TEMP_RATIO = 0.0002
    COOLING_RATIO = 0.001
    UPDATED_TEMPS = []

    if bms.data.cell_temperatures:
        heat_increase = bms.data.pack_current**2 * PROPORTIONAL_TEMP_RATIO
        for t in bms.data.cell_temperatures:
            heat_decrease = (t - ROOM_TEMP) * COOLING_RATIO
            change_in_temp = (heat_increase - heat_decrease)*bms.update_interval
            UPDATED_TEMPS.append(t + change_in_temp)
        
        bms.data.cell_temperatures = UPDATED_TEMPS
    # print(bms.data.cell_temperatures)

def update_precharge_voltage(bms: BMS):
    if bms.current_state == BMSState.PRECHARGING:
        if bms.data.precharge_voltage < (sum(bms.data.cell_voltages)):
            bms.data.precharge_voltage = bms.data.precharge_voltage + 0.02*(sum(bms.data.cell_voltages) - bms.data.precharge_voltage)
    else:
        bms.data.precharge_voltage = 0.0

def update_pack_current(bms: BMS):
     if bms.current_state == BMSState.SATURATION_CHARGE:
        bms.data.pack_current *= 0.9999
     if bms.current_state == BMSState.BALANCING_CHARGE:
        bms.data.pack_current = 0.0

def balance_cells(bms: BMS):
    if bms.current_state == BMSState.BALANCING_CHARGE or bms.current_state == BMSState.SATURATION_CHARGE:
        mini = min(bms.data.cell_voltages)
        maxi = max(bms.data.cell_voltages)
        if maxi - mini > 0.002:
            for i in range(len(bms.data.cell_voltages)):
                if bms.data.cell_voltages[i] == maxi:
                    bms.data.cell_voltages[i] -= 0.001
        



  


class BMSSimulator:
    def __init__(self):
        self.bms = BMS()
        self.events: List[ScheduledEvent] = []
        
    def add_event(self, time: float, param: str, value: any):
    
        self.events.append(ScheduledEvent(time, param, value))
        our_func =  lambda x: x.time
        self.events.sort(key=our_func)
        
    def run(self, duration: float):
        print_interval = 0.5
        next_print_time = 0.0

        start_time = time.time()
        while (current_time := time.time() - start_time) < duration:
            while self.events and self.events[0].time <= current_time:
                event = self.events.pop(0)
                setattr(self.bms.data, event.param, event.value)
                print(f"t={current_time:.1f}s: Set {event.param} to {event.value}")

            self.bms.update()

# PHYSICAL LOGIC TO UPDATE SOC AND VOLTAGE
            update_soc(self.bms)
            update_voltage(self.bms)
            update_cell_temperatures(self.bms)
            update_precharge_voltage(self.bms)
            update_pack_current(self.bms)
            balance_cells(self.bms)

            if current_time >= next_print_time:

                v_min = min(self.bms.data.cell_voltages)
                v_max = max(self.bms.data.cell_voltages)
                t_min = min(self.bms.data.cell_temperatures)
                t_max = max(self.bms.data.cell_temperatures)

                print(
                    f"t={current_time:<4.1f}s | "
                    f"State: {self.bms.current_state.name:<20} | "
                    f"SoC: {self.bms.SOC:<7.2%} | "
                    f"Volts: [{v_min:.2f}..{v_max:.2f}] V | "
                    f"Temps: [{t_min:.1f}..{t_max:.1f}] C"
                )
                next_print_time += print_interval

        
            time.sleep(self.bms.update_interval)
