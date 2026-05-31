# TODO: this file returns dummy data: everything should be replaced by calls to your logic
# Feel free to implement your logic within this process, or make calls to an external service

from datetime import datetime, timedelta
import streamlit as st

from utils import SLOT_MINUTES, compute_soc, get_current_time_to_nearest_30_minutes, apply_charge_window, get_start_index_and_num_slots, compute_soc, get_time_index
from models import ChargerState, DemoAdminState, CombinedState

PERIOD = timedelta(minutes=30)

class Car:
    """A class representing the car and its state. This is a placeholder and can be expanded with more functionality as needed."""

    def __init__(self, initial_soc: float, car_is_charging: bool, charge_is_override: bool, car_is_plugged_in: bool, scheduled_charge_start_time: str = "10:00", scheduled_charge_interval: int = 60, override_charge_interval: int = 30, charge_increment_per_30_minutes: float = 0.05):
        self.car_is_plugged_in = car_is_plugged_in
        self.soc = initial_soc
        self.car_is_charging = car_is_charging
        self.charge_is_override = charge_is_override
        # This is used to store the next scheduled charge time based on the optimization model
        self.scheduled_charge_start_time = scheduled_charge_start_time
        # This is used to store the charging period when a scheduled charge is set (e.g. 30 mins)
        self.scheduled_charge_interval = scheduled_charge_interval  
        # This is used to store the charging period when the user manually overrides the schedule
        self.override_charge_interval = override_charge_interval  
        # Charge increment per 30 minutes of charging. This is a simplification and can be replaced with a more complex charging curve if desired. (Aggressive at the beginning then slows down at 80% for example)
        self.charge_increment_per_30_minutes = charge_increment_per_30_minutes
        # set up initial (default) states needed for the car. 
        self.initial_anchor_rounded_time = get_current_time_to_nearest_30_minutes()
        self.states = self._setup_initial_states()

    def _setup_initial_states(self):
        """Set up any initial states or variables needed for the car. 
        Precomputed timeline of the car’s behaviour over the next 24 hours, broken into 30-minute chunks.
        Assumption: schedule is hardcoded for now, but eventually this should be determined by the backend based on an optimization model
        Fill in the times, soc, and charging status for the day ahead. A full day has: 24 hours × 2 slots per hour = 48 intervals
        Starting point is the current time as we are not intersted in plotting the past.
        First point should be taken from the initial ChargerState, and subsequent points can be determined based on the charging schedule.
        By default, the SOC is controlled by the schedule. We will account for when the uesr manually overrides the schedule with the "charge_is_override" toggle, which will be passed in the ChargerState. When "charge_is_override" is True, we can assume the car is charging regardless of what the schedule says."""
        
        num_points = 24 * 60 // SLOT_MINUTES

        times = [self.initial_anchor_rounded_time +
                 i * PERIOD for i in range(num_points)]

        # --- charging flags (single source of truth) ---
        car_is_charging = [False] * num_points
        charge_is_override = [False] * num_points

        # schedule-based charging window
        start_index, num_slots = get_start_index_and_num_slots(
            rounded_time=self.initial_anchor_rounded_time,
            scheduled_charge_start_time=self.scheduled_charge_start_time,
            scheduled_charge_interval=self.scheduled_charge_interval,
            period=PERIOD
        )

        apply_charge_window(car_is_charging, start_index,
                            num_slots, mode="schedule", state="start")

        # --- SOC simulation (pure) ---
        socs = compute_soc(
            self.soc,
            car_is_charging,   # only schedule for now
            self.charge_increment_per_30_minutes
        )

        # --- build states ---
        states = []
        for i in range(num_points):
            states.append(
                CombinedState(
                    time=times[i],
                    charger_state=ChargerState(
                        soc=socs[i],
                        car_is_charging=car_is_charging[i],
                        charge_is_override=charge_is_override[i],
                    )
                )
            )

        return states


    def get_future_states(self) -> list[CombinedState]:
        """Return a list of future states for the system. This is used for plotting the charge trajectory."""
        # TODO: replace this with your logic
        return self.states
    

    def get_live_car_state(self, demo_state: DemoAdminState) -> ChargerState:
        # TODO: replace this with your logic. Feel free to rewrite to combine with the function above if necessary.
        # When you're done, we shouldn't have these toggles in the frontend; they should be determined by the backend.
        # Get the current state of the car based on the current time from the demo state. Ued for diplaying the current SOC and charging status in the frontend,
        """with st.sidebar:
            car_is_charging = st.toggle(
                "Currently Charging", value=False, disabled=not demo_state.car_is_plugged_in
            )
            charge_is_override = st.toggle(
                "Charging is Override", value=False, disabled=not demo_state.car_is_plugged_in
            )"""

        # Retrieve index of the current time in the states timeline
        index = get_time_index(current_time=demo_state.current_time,
                               anchor_start_time=self.initial_anchor_rounded_time)
        
        # Check if car i plugged in - if not, we should return a state with car_is_charging and charge_is_override set to False, regardless of the precomputed states timeline, to avoid confusion for the user in the frontend (e.g. showing "Yes" for charging when the car isn't even plugged in would be confusing)
        # Note: we haven't changed the state of the precomputed states timeline based on whether the car is plugged in or not, as we want to preserve the original schedule and SOC trajectory for when the car does get plugged in, but we just want to make sure we show the correct charging status in the frontend based on whether the car is plugged in or not.
        if not demo_state.car_is_plugged_in:
            return ChargerState(
                soc=self.states[index].charger_state.soc,  # we can still show the SOC even if the car isn't plugged in, as this is a static value that doesn't depend on the charging status
                car_is_charging=False,
                charge_is_override=False
            )
        # return the corresponding ChargerState based on the current time.
        return self.states[index].charger_state
        #return ChargerState(
            #soc=self.soc, car_is_charging=self.car_is_charging, charge_is_override=self.charge_is_override
        #)
    
    def get_car_state_after_schedule(self) -> ChargerState:
        """This function is used to display the expected SOC after the scheduled charge in the frontend, based on the anchor time and scheduled time (to retrieve the exact index after charging completes). This should reflect the impact of the schedule on the SOC, without any user overrides."""
            # Retrieve index of the time when the scheduled charge completes in the states timeline
        start_index, num_slots = get_start_index_and_num_slots(
            rounded_time=self.initial_anchor_rounded_time,
            scheduled_charge_start_time=self.scheduled_charge_start_time,
            scheduled_charge_interval=self.scheduled_charge_interval,
            period=PERIOD
        )

        # Now that we have the start index and number of slots for the scheduled charge, there are 2 possible scenarios for the SOC after the schedule:
        # 1. If there are no user overrides, then the SOC after the schedule can be directly retrieved from the precomputed states timeline at the index corresponding to the end of the scheduled charge
        # 2. If there are user overrides, then we need to to retrieve the index jut before a False override flag after the start index, to account for the user manually stopping the charge during the scheduled period.

            # Check for user overrides during the scheduled charge period
        charge_is_override = [s.charger_state.charge_is_override for s in self.states[start_index: start_index + num_slots]]
        for i in range(len(charge_is_override)):
            if charge_is_override[i] == True:
                # If there is a False override flag, it means the user manually stopped the charge during the scheduled period. In this case, we should retrieve the SOC just before this point to reflect the impact of the schedule without the user override.
                return self.states[start_index + i].charger_state
        # Default case: no user overrides, return the SOC at the end of the scheduled charge period
        return self.states[start_index + num_slots].charger_state


        

    def handle_start_charge(self, current_time: datetime):
        """This should update the relevant states to reflect that the car is now charging, and that the schedule is being overridden by the user. 
            For simplicity, we can assume that when the user manually starts charging, they want to charge for the duration specified in "override_charge_interval". 
            This means we should set "charge_is_override" to True for the next "override_charge_interval" minutes, and set "car_is_charging" to True for those intervals as well."""
        
        # TODO: handle when the user presses the "Start Charge" button

        # Warning message if the user tries to start charging when the car isn't plugged in.
        # This message is extra safe since the "Stop Charge" button should be disabled when the car isn't plugged in, but it's good to have just in case.
        if not self.car_is_plugged_in:
            st.warning("Car is not plugged in.")
            return
        
        st.toast("Starting charge!", icon="🚀")

        num_points = len(self.states)

        start_index = get_time_index(current_time, self.initial_anchor_rounded_time)
        num_slots = self.override_charge_interval // SLOT_MINUTES

        # extract flags from state
        car_is_charging = [s.charger_state.car_is_charging for s in self.states]
        charge_is_override = [
            s.charger_state.charge_is_override for s in self.states]

        currently_in_override = charge_is_override[start_index]
        mode = "override" if currently_in_override else "schedule"
        state = "start"

        # apply override window
        apply_charge_window(car_is_charging, start_index,
                            num_slots, mode=mode, state=state)
        apply_charge_window(charge_is_override, start_index,
                            num_slots, mode=mode, state=state)

        # recompute SOC from the point of the override onwards, based on the new charging flags.
        socs = compute_soc(
            self.states[start_index - 1].charger_state.soc if start_index > 0 else self.soc,
            car_is_charging,
            self.charge_increment_per_30_minutes,
        )

        # write back into state
        for i in range(num_points):
            self.states[i].charger_state.car_is_charging = car_is_charging[i]
            self.states[i].charger_state.charge_is_override = charge_is_override[i]
            self.states[i].charger_state.soc = socs[i]
        
        


    def handle_stop_charge(self, current_time: datetime):
        # TODO: handle when the user presses the "Stop Charge" button

        # Warning message if the user tries to start charging when the car isn't plugged in.
        # This message is extra safe since the "Stop Charge" button should be disabled when the car isn't plugged in, but it's good to have just in case.
        if not self.car_is_plugged_in:
            st.warning("Car is not plugged in.")
            return
        
        st.toast("Stopping charge", icon="⚠️")
        # Reverse the override when the user stops charging, by setting "charge_is_override" to False and "car_is_charging" to False for the next "override_charge_interval" minutes.
        num_points = len(self.states)

        start_index = get_time_index(
            current_time, self.initial_anchor_rounded_time)
        num_slots = self.override_charge_interval // SLOT_MINUTES

        # extract flags from state
        car_is_charging = [
            s.charger_state.car_is_charging for s in self.states]
        charge_is_override = [
            s.charger_state.charge_is_override for s in self.states]

        # get the current mode (whether chedule or override) for the current time slot, to determine how to update the flags when the user stops charging. If we are currently in override mode, we can assume the user wants to stop the entire override period. If we are currently in schedule mode, we can assume the user just wants to stop the current charging slot and revert back to the schedule for subsequent slots.
        currently_in_override = charge_is_override[start_index]
        mode = "override" if currently_in_override else "schedule"

        # apply override window
        apply_charge_window(car_is_charging, start_index,
                            num_slots, mode=mode, state="stop")
        apply_charge_window(charge_is_override, start_index,
                            num_slots, mode=mode, state="stop")

        # recompute SOC from the point of the override onwards, based on the new charging flags.
        socs = compute_soc(
            self.states[start_index -
                        1].charger_state.soc if start_index > 0 else self.soc,
            car_is_charging,
            self.charge_increment_per_30_minutes
        )

        # write back into state
        for i in range(num_points):
            self.states[i].charger_state.car_is_charging = car_is_charging[i]
            self.states[i].charger_state.charge_is_override = charge_is_override[i]
            self.states[i].charger_state.soc = socs[i]



