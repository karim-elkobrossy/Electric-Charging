import datetime
from os import times
import streamlit as st

from backend import Car
from models import DemoAdminState
from plotting import plot_upcoming_charges
from utils import get_current_time_to_nearest_30_minutes


def get_demo_state() -> DemoAdminState:
    rounded_time = get_current_time_to_nearest_30_minutes()
    with st.sidebar:
        st.subheader("Demo Admin Controls")
        st.write("Use these controls to simulate the car and charger state.")
        
        current_time = st.time_input(
            "Current Time", rounded_time, key="current_time")
        # Add back in the date to the time
        current_time = rounded_time.replace(
            hour=current_time.hour, minute=current_time.minute
        )
            
        car_is_plugged_in = st.toggle("Plugged in", value=True)

    return DemoAdminState(
        car_is_plugged_in=car_is_plugged_in, current_time=current_time
    )


def controls(current_time: datetime.time, car_is_plugged_in: bool, car_is_charging: bool, charge_is_override: bool):
    st.subheader("Controls")
    c1, c2 = st.columns([1, 1])

    # TODO: Rename and enable/disable these buttons based on the car/charger state
    return (
        c1.button("Start Charging", disabled=not car_is_plugged_in,
                  on_click=user_car.handle_start_charge, args=(demo_state.current_time,)),
        c2.button("Stop Charging", disabled=not car_is_plugged_in or not car_is_charging,
                  on_click=user_car.handle_stop_charge, args=(demo_state.current_time,)),
    )


if __name__ == "__main__":
    demo_state = get_demo_state()
    # Simulate getting the car state from the backend based on the demo state. In a real application, this would involve making API calls to the backend to get the current state of the car and charger.
    # time intervals are in minutes, and scheduled_charge_time is in HH:MM format.
    initial_soc = 0.5
    scheduled_charge_start_time = "5:00"
    scheduled_charge_interval = 60
    charge_increment_per_30_minutes = 0.05
    override_charge_interval = 60

    # Preserve car state across interactions using session state. In a real application, the car state would be stored in the backend and retrieved via API calls, but for this demo we can store it in session state to allow the user to see the impact of their controls on the charge schedule and SOC over time.
    if "car" not in st.session_state:
        st.session_state.car = Car(
            initial_soc=0.5,
            car_is_charging=False,
            charge_is_override=False,
            car_is_plugged_in=demo_state.car_is_plugged_in,
            charge_increment_per_30_minutes=charge_increment_per_30_minutes,
            scheduled_charge_start_time=scheduled_charge_start_time,
            scheduled_charge_interval=scheduled_charge_interval,
            override_charge_interval=override_charge_interval,
        )

    user_car = st.session_state.car
    
    # Current state of charge. Retrieve the car state based on the current demo state (time chosen), and display the SOC in the frontend. This should update based on the current time and whether the car is charging or not according to the schedule and user controls.
    live_car_state = user_car.get_live_car_state(demo_state)
    
    # STATUS
    if demo_state.car_is_plugged_in:
        if live_car_state.charge_is_override:
            st.success("⚡ Charging (Manual Override Active)")
        elif live_car_state.car_is_charging:
            st.info("🔋 Charging (Scheduled)")
        else:
            st.warning("🔌 Plugged in, but not charging")
    else:
        st.error("🚫 Not plugged in — charging is disabled. Please plug in the car to enable charging controls. Schedule is still displayed, but the car will not charge.")


    # METRICS
    st.subheader("🔋 Battery Overview")

    m1, m2, m3 = st.columns([1, 1, 1.3])

    m1.metric(
        label="Current SOC",
        value=f"{live_car_state.soc * 100:.0f}%"
    )

    m2.metric(
        label="After Scheduled Charge",
        value=f"{user_car.get_car_state_after_schedule().soc * 100:.0f}%"
    )

    m3.metric(
        label="Scheduled Window",
        value=f"{scheduled_charge_start_time} ({scheduled_charge_interval} mins)"
    )


    # CONTROL CENTER
    st.subheader("⚙️ Charging Controls")

    c1, c2 = st.columns(2)

    start_label = "Start Charging"
    stop_label = "Stop Charging"

    if not demo_state.car_is_plugged_in:
        start_label = "🔌 Plug in to start charging"

    if not demo_state.car_is_plugged_in:
        stop_label = "🔌 Plug in to stop charging"
    elif not live_car_state.car_is_charging:
        stop_label = "Not currently charging"

    c1.button(
        start_label,
        disabled=not demo_state.car_is_plugged_in,
        on_click=user_car.handle_start_charge,
        args=(demo_state.current_time,)
    )

    c2.button(
        stop_label,
        disabled=not demo_state.car_is_plugged_in or not live_car_state.car_is_charging,
        on_click=user_car.handle_stop_charge,
        args=(demo_state.current_time,)
    )


    # SCHEDULE VISUAL
    st.subheader("📈 Charging Schedule")

    st.plotly_chart(
        plot_upcoming_charges(
            user_car.get_future_states(),
            current_time=demo_state.current_time,
        )
    )


    # DETAILS
    with st.expander("ℹ️ Charging Details"):
        st.write(f"Plugged in: {'Yes' if demo_state.car_is_plugged_in else 'No'}")
        st.write(
            f"Currently charging: {'Yes' if live_car_state.car_is_charging else 'No'}")
        st.write(
            f"Manual override: {'Yes' if live_car_state.charge_is_override else 'No'}")

        if not demo_state.car_is_plugged_in:
            st.caption(
                "Schedule is shown for reference only. The car will not charge until plugged in.")
