from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from enum import Enum, auto





class DriveMode(Enum):
    STANDARD = auto()
    ENDURANCE = auto()
    QUALIFYING = auto()

@dataclass
class CANOutput:
    """Tried to build my ow CAN EMEVELOPE"""
    max_allowed_discharge_current: float = 0.0
    max_allowed_charge_current: float = 0.0 
    bms_status_ok: bool = False


@dataclass
class BMSData:
    """I will want to use thiss data class to sroe all the data for my sensors and inoputs as well as some other info like shutdown circuti stte etc.."""

    glv_switch: bool = False
    trac_switch: bool = False
    charger_connected: bool = False
    brake_pedal_pressed: bool = False
    ready_to_drive_button_pressed: bool = False
    drive_mode_selection: DriveMode = DriveMode.STANDARD
    manual_reset: bool = False
    brake_pedal_pressed: bool = False
    precharge_voltage: float = 0.0
    speed_charging: bool = False
   
    shutdown_circuit_closed: bool = False
    contactors_closed: bool = False
    
    pack_current: float = 0.0
    precharge_voltage: float = 0.0
    cell_voltages: list[float] = field(default_factory=list)
    cell_temperatures: list[float] = field(default_factory=list)
    
    imd_ok: bool = True
    bspd_ok: bool = True

class BMSState(Enum):
    OFF = auto()
    LV = auto()
    HEALTH = auto()
    BATTERY_HEALTH = auto()
    PRECHARGING = auto()
    ENERGIZED = auto()
    STANDARD_DRIVE = auto()
    ENDURANCE_DRIVE = auto()
    QUALIFYING_DRIVE = auto()
    DERATING = auto()
    REGEN = auto()
    BULK_CHARGE = auto()
    SATURATION_CHARGE = auto()
    BALANCING_CHARGE = auto()
    FAULT = auto()



def check_driving_faults(data: BMSData, MAX_TEMP: float = 60.0, MIN_TEMP: float = -20.0, MAX_VOLTAGE: float = 4.20, MIN_VOLTAGE: float = 2.50, MAX_CURRENT: float = 60.0, MIN_CURRENT: float = -20.0) -> bool:
    """
    Tjis i just made so we dont have to reperat myself in every satate.
    """
 
    if not data.imd_ok or not data.bspd_ok:
        print("FAULT: IMD or BSPD fault detected.")
        return True

    #    then check no cell is over or under temperature
    if data.cell_temperatures:
    # Datasheet: Discharge temp range is -20°C to 60°C
        if max(data.cell_temperatures) > MAX_TEMP or min(data.cell_temperatures) < MIN_TEMP:
            print("FAULT: Cell temperature is outside the safe discharge range.")
            return True
    # then check no cell is over or under voltage FOR US 
    if data.cell_voltages:
        # Datasheet: Voltage range is 2.50V to 4.20V
        if max(data.cell_voltages) > MAX_VOLTAGE or min(data.cell_voltages) < MIN_VOLTAGE:
            print("FAULT: cell voltage is outside the safe range.")
            return True
    if data.pack_current > MAX_CURRENT or data.pack_current < MIN_CURRENT:
        print("FAULT: pack current is outside the safe range.")
        return True
            
    return False


def check_charging_faults(data: BMSData, MAX_TEMP: float = 45.0, MIN_TEMP: float = 0.0, MAX_VOLTAGE: float = 4.20, MIN_VOLTAGE: float = 2.50, MAX_CURRENT: float = 0.0, MIN_CURRENT: float = -15.0) -> bool:
    """
    Same as above but for charging.
    """
 
    if not data.imd_ok:
        print("FAULT: IMD fault detected.")
        return True
  
    if data.cell_temperatures:
    # Datasheet: Charge temp range is 0°C to 45°C
        if max(data.cell_temperatures) > MAX_TEMP or min(data.cell_temperatures) < MIN_TEMP:
            print("FAULT: cell temperature is outside the safe CHARGING range.")
            return True

    if data.cell_voltages:
    # Datasheet: Voltage range is 2.50V to 4.20V
        if max(data.cell_voltages) > MAX_VOLTAGE or min(data.cell_voltages) < MIN_VOLTAGE:
            print("FAULT: ccell voltage is outside the safe range.")
            return True
    if data.pack_current < MIN_CURRENT or data.pack_current >MAX_CURRENT:
        print("FAULT: pack current is outside the safe range.")
        return True
  
    return False


class State(ABC):
    """Abstract base class for all states"""
    @abstractmethod
    def check(self, data: BMSData) -> BMSState:
        """Check conditions and return next state if transition needed"""
        pass


class OffState(State):
    def check(self, data: BMSData) -> BMSState:
        if data.glv_switch or data.charger_connected:
            data.shutdown_circuit_closed = True
            return BMSState.LV
        return BMSState.OFF

class LVState(State):
    def check(self, data: BMSData) -> BMSState:
        if check_driving_faults(data):
            return BMSState.FAULT
        if not (data.glv_switch or data.charger_connected):
            data.shutdown_circuit_closed = False
            return BMSState.OFF
        if data.trac_switch and data.brake_pedal_pressed and not(data.charger_connected):
            return BMSState.HEALTH
        if data.charger_connected:
            return BMSState.BATTERY_HEALTH
        return BMSState.LV

class HealthState(State):
    def check(self, data: BMSData) -> BMSState:
        if check_driving_faults(data):
            data.shutdown_circuit_closed = False
            return BMSState.FAULT
        if not (data.glv_switch or data.charger_connected):
            data.shutdown_circuit_closed = False
            return BMSState.OFF
        return BMSState.PRECHARGING

class BatteryHealthState(State):
    def check(self, data: BMSData) -> BMSState:
        if check_driving_faults(data):
            data.shutdown_circuit_closed = False
            return BMSState.FAULT
        if not (data.glv_switch or data.charger_connected):
            data.shutdown_circuit_closed = False
            return BMSState.OFF
        return BMSState.BULK_CHARGE
       

class PrechargingState(State):
    def check(self, data: BMSData) -> BMSState:

        if check_driving_faults(data):
            data.shutdown_circuit_closed = False
            return BMSState.FAULT
        if not (data.glv_switch):
            data.shutdown_circuit_closed = False
            return BMSState.OFF
        if data.precharge_voltage > 0.90*(sum(data.cell_voltages)):
            data.contactors_closed = True
            print("Precharge voltage reached 90% of cell voltage")
            return BMSState.ENERGIZED
        return BMSState.PRECHARGING

class EnergizedState(State):
    def check(self, data: BMSData) -> BMSState:
        if check_driving_faults(data):
            data.shutdown_circuit_closed = False
            return BMSState.FAULT
        if not (data.glv_switch):
            data.shutdown_circuit_closed = False
            return BMSState.OFF
        if data.ready_to_drive_button_pressed:
            return BMSState.STANDARD_DRIVE
    
        return BMSState.ENERGIZED

class StandardDriveState(State):
    def check(self, data: BMSData) -> BMSState:
        if check_driving_faults(data):
            data.shutdown_circuit_closed = False
            return BMSState.FAULT
        if not (data.trac_switch):
            data.shutdown_circuit_closed = False
            return BMSState.LV
        # if not (data.glv_switch):
        #     data.shutdown_circuit_closed = False
        #     return BMSState.OFF
        if data.drive_mode_selection == DriveMode.STANDARD:
            return BMSState.STANDARD_DRIVE
        if data.drive_mode_selection == DriveMode.ENDURANCE:
            return BMSState.ENDURANCE_DRIVE
        if data.drive_mode_selection == DriveMode.QUALIFYING:
            return BMSState.QUALIFYING_DRIVE
        if data.pack_current < 0:
            return BMSState.REGEN

        return BMSState.STANDARD_DRIVE

class EnduranceDriveState(State):

    def check(self, data: BMSData) -> BMSState:
        if check_driving_faults(data):
            data.shutdown_circuit_closed = False
            return BMSState.FAULT
        if not (data.trac_switch):
            data.shutdown_circuit_closed = False
            return BMSState.LV
        # if not (data.glv_switch):
        #     data.shutdown_circuit_closed = False
        #     return BMSState.OFF
        if data.drive_mode_selection == DriveMode.STANDARD:
            return BMSState.STANDARD_DRIVE
        if data.drive_mode_selection == DriveMode.ENDURANCE:
            return BMSState.ENDURANCE_DRIVE
        if data.drive_mode_selection == DriveMode.QUALIFYING:
            return BMSState.QUALIFYING_DRIVE

        return BMSState.ENDURANCE_DRIVE

class QUALIFYINGDriveState(State):
    def check(self, data: BMSData) -> BMSState:
        if check_driving_faults(data):
            data.shutdown_circuit_closed = False
            return BMSState.FAULT
        if not (data.trac_switch):
            data.shutdown_circuit_closed = False
            return BMSState.LV
        # if not (data.glv_switch):
        #     data.shutdown_circuit_closed = False
        #     return BMSState.OFF
        if data.drive_mode_selection == DriveMode.STANDARD:
            return BMSState.STANDARD_DRIVE
        if data.drive_mode_selection == DriveMode.ENDURANCE:
            return BMSState.ENDURANCE_DRIVE
        if data.drive_mode_selection == DriveMode.QUALIFYING:
            return BMSState.QUALIFYING_DRIVE
        return BMSState.QUALIFYING_DRIVE

class DeratingState(State):
    def check(self, data: BMSData) -> BMSState:
        return BMSState.DERATING

class RegenState(State):
    def check(self, data: BMSData) -> BMSState:
        if check_driving_faults(data):
            data.shutdown_circuit_closed = False
            return BMSState.FAULT
        # if not (data.glv_switch):
        #     data.shutdown_circuit_closed = False
        #     return BMSState.OFF
        if data.pack_current > 0:
            return BMSState.STANDARD_DRIVE
        return BMSState.REGEN

class BulkChargeState(State):
    def check(self, data: BMSData) -> BMSState:
        if not (data.charger_connected):
            data.shutdown_circuit_closed = False
            return BMSState.OFF
        if data.speed_charging:
            if check_charging_faults(data, MAX_CURRENT=0.0, MIN_CURRENT=-20.0):
                data.shutdown_circuit_closed = False
                return BMSState.FAULT

        else:
            if check_charging_faults(data):
                data.shutdown_circuit_closed = False
                return BMSState.FAULT

        if sum(data.cell_voltages) > 25 + 0.8*(42-25):
            return BMSState.SATURATION_CHARGE
        else:
            return BMSState.BULK_CHARGE

        return BMSState.BULK_CHARGE

class SaturationChargeState(State):
    def check(self, data: BMSData) -> BMSState:
        if not (data.charger_connected):
            data.shutdown_circuit_closed = False
            return BMSState.OFF
        if data.speed_charging:
            if check_charging_faults(data, MAX_CURRENT=0.0, MIN_CURRENT=-20.0):
                data.shutdown_circuit_closed = False
                return BMSState.FAULT
            if sum(data.cell_voltages) > 25 + 0.95*(42-25):
                return BMSState.BALANCING_CHARGE
        else:
            if check_charging_faults(data):
                data.shutdown_circuit_closed = False
                return BMSState.FAULT
            if data.pack_current > -0.8 or sum(data.cell_voltages) > 25 + 0.98*(42-25):
                return BMSState.BALANCING_CHARGE
            
        return BMSState.SATURATION_CHARGE

class BalancingChargeState(State):
    def check(self, data: BMSData) -> BMSState:
        if not (data.charger_connected):
            data.shutdown_circuit_closed = False
            data.charger_connected = False
            return BMSState.OFF

        if data.speed_charging:
            if check_charging_faults(data, MAX_CURRENT=0.0, MIN_CURRENT=-20.0):
                data.shutdown_circuit_closed = False
                return BMSState.FAULT
            data.shutdown_circuit_closed = False
            return BMSState.OFF
        else:
            if check_charging_faults(data):
                data.shutdown_circuit_closed = False
                return BMSState.FAULT
            mini = min(data.cell_voltages)
            maxi = max(data.cell_voltages)
            if maxi - mini > 0.001:
                return BMSState.BALANCING_CHARGE
            else:
                data.shutdown_circuit_closed = False
                data.charger_connected = False
                return BMSState.OFF
        
        return BMSState.BALANCING_CHARGE

class FaultState(State):
    def check(self, data: BMSData) -> BMSState:
        if data.manual_reset:
            return BMSState.OFF

        return BMSState.FAULT
