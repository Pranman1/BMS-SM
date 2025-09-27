from bms_states import *

class BMS:
    update_interval = 0.01
    def __init__(self):
        self.data = BMSData()
        self.can_output = CANOutput()


        self.states = {
            BMSState.OFF: OffState(),
            BMSState.LV: LVState(),
            BMSState.HEALTH: HealthState(),
            BMSState.BATTERY_HEALTH: BatteryHealthState(),
            BMSState.PRECHARGING: PrechargingState(),
            BMSState.ENERGIZED: EnergizedState(),
            BMSState.STANDARD_DRIVE: StandardDriveState(),
            BMSState.ENDURANCE_DRIVE: EnduranceDriveState(),
            BMSState.QUALIFYING_DRIVE: QUALIFYINGDriveState(),
            BMSState.DERATING: DeratingState(),
            BMSState.REGEN: RegenState(),
            BMSState.BULK_CHARGE: BulkChargeState(),
            BMSState.SATURATION_CHARGE: SaturationChargeState(),
            BMSState.BALANCING_CHARGE: BalancingChargeState(),
            BMSState.FAULT: FaultState(),
        }
        self.current_state = BMSState.OFF
        self.previous_state = None
        self.SOC = 1.0
        self.SOH = 1.0
    
    def update(self) -> None:
        next_state = self.states[self.current_state].check(self.data)
        if next_state != self.current_state:
            print(f"State transition: {self.current_state.name} -> {next_state.name}")
            self.previous_state = self.current_state
            self.current_state = next_state
        