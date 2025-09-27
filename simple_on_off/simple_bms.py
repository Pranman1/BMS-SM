from dataclasses import dataclass
from abc import ABC, abstractmethod
import time as time_lib
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np
from typing import List, Tuple

@dataclass
class BMSData:
    """Minimal BMS data"""
    power_switch: bool = False

class State(ABC):
    @abstractmethod
    def check(self, data: BMSData) -> str:
        pass

class OffState(State):
    def check(self, data: BMSData) -> str:
        return "ON" if data.power_switch else "OFF"

class OnState(State):
    def check(self, data: BMSData) -> str:
        return "OFF" if not data.power_switch else "ON"

class BMS:
    def __init__(self):
        self.data = BMSData()
        self.state_map = {
            "OFF": OffState(),
            "ON": OnState()
        }
        self.current_state = self.state_map["OFF"]
        self.state_name = "OFF"
        # For visualization
        self.history: List[Tuple[float, str, str]] = []  # [(time, state, trigger)]
        self.start_time = time_lib.time()
        
    def update(self):
        next_state = self.current_state.check(self.data)
        if next_state != self.state_name:
            trigger = f"power_switch={'ON' if self.data.power_switch else 'OFF'}"
            current_time = time_lib.time() - self.start_time
            self.history.append((current_time, next_state, trigger))
            print(f"t={current_time:.1f}s: {self.state_name} -> {next_state} ({trigger})")
            self.state_name = next_state
            self.current_state = self.state_map[next_state]

class BMSVisualizer:
    def __init__(self, bms: BMS):
        self.bms = bms
        # Setup plot
        self.fig, (self.ax1, self.ax2) = plt.subplots(2, 1, height_ratios=[3, 1], figsize=(10, 8))
        self.fig.suptitle('BMS State Machine Visualization')
        
        # State diagram (top)
        self.ax1.clear()
        self.ax1.set_title('State Diagram')
        # Draw states as circles
        self.off_pos = np.array([0.3, 0.5])
        self.on_pos = np.array([0.7, 0.5])
        circle = plt.Circle(self.off_pos, 0.1, fill=True, color='lightgray')
        self.ax1.add_patch(circle)
        circle = plt.Circle(self.on_pos, 0.1, fill=True, color='lightgray')
        self.ax1.add_patch(circle)
        # Add labels
        self.ax1.text(0.3, 0.5, 'OFF', horizontalalignment='center')
        self.ax1.text(0.7, 0.5, 'ON', horizontalalignment='center')
        # Add arrows
        self.ax1.annotate('', xy=(0.6, 0.55), xytext=(0.4, 0.55),
                         arrowprops=dict(arrowstyle='->'))
        self.ax1.annotate('', xy=(0.4, 0.45), xytext=(0.6, 0.45),
                         arrowprops=dict(arrowstyle='->'))
        self.ax1.text(0.5, 0.6, 'power_switch=ON', horizontalalignment='center')
        self.ax1.text(0.5, 0.4, 'power_switch=OFF', horizontalalignment='center')
        self.ax1.set_xlim(0, 1)
        self.ax1.set_ylim(0, 1)
        self.ax1.axis('off')
        
        # Timeline (bottom)
        self.ax2.set_title('State Timeline')
        self.ax2.set_xlabel('Time (s)')
        self.ax2.set_ylabel('State')
        self.ax2.set_ylim(-0.5, 1.5)
        self.ax2.set_yticks([0, 1])
        self.ax2.set_yticklabels(['OFF', 'ON'])
        self.ax2.grid(True)
        
        # Animation
        self.anim = FuncAnimation(self.fig, self.update, interval=100)
        plt.tight_layout()
        
    def update(self, frame):
        if not self.bms.history:
            return
        
        # Update current state highlight
        self.ax1.patches[0].set_color('lightgray')  # OFF state
        self.ax1.patches[1].set_color('lightgray')  # ON state
        if self.bms.state_name == "OFF":
            self.ax1.patches[0].set_color('lightgreen')
        else:
            self.ax1.patches[1].set_color('lightgreen')
            
        # Update timeline
        self.ax2.clear()
        self.ax2.set_title('State Timeline')
        self.ax2.set_xlabel('Time (s)')
        self.ax2.set_ylabel('State')
        self.ax2.set_ylim(-0.5, 1.5)
        self.ax2.set_yticks([0, 1])
        self.ax2.set_yticklabels(['OFF', 'ON'])
        self.ax2.grid(True)
        
        # Plot state changes
        times = [0] + [h[0] for h in self.bms.history]
        states = ['OFF'] + [h[1] for h in self.bms.history]
        y_values = [0 if s == 'OFF' else 1 for s in states]
        
        # Plot line
        self.ax2.step(times, y_values, where='post')
        
        # Add transition labels
        for time, state, trigger in self.bms.history:
            y = 1 if state == 'ON' else 0
            self.ax2.annotate(trigger, (time, y), 
                            xytext=(0, 10 if y == 1 else -10),
                            textcoords='offset points',
                            ha='center', va='center',
                            rotation=45)
            
        # Adjust x-axis to show a bit more than the current time
        current_time = time_lib.time() - self.bms.start_time
        self.ax2.set_xlim(-0.1, max(5, current_time + 1))
        
    def show(self):
        plt.show()
