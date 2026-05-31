from datetime import datetime, timedelta
PERIOD = timedelta(minutes=30)
SLOT_MINUTES = 30

def get_current_time_to_nearest_30_minutes():
    """Return the current time, rounded to the nearest 30 minutes"""
    now = datetime.now()
    minutes = 30 * round(now.minute / 30)
    return now.replace(minute=0, second=0, microsecond=0) + timedelta(minutes=minutes)

def get_start_index_and_num_slots(rounded_time: datetime, scheduled_charge_start_time: str, scheduled_charge_interval: int, period: timedelta):
    """Helper function to convert the scheduled charge time and interval into the corresponding index and number of slots for our 30-minute interval plotting"""
    """Convert scheduled charge time + interval into index and slot count."""

    scheduled_dt = datetime.combine(
        rounded_time.date(),
        datetime.strptime(scheduled_charge_start_time, "%H:%M").time()
    )
    if scheduled_dt < rounded_time:
        scheduled_dt += timedelta(days=1)

    delta_minutes = (scheduled_dt - rounded_time).total_seconds() / 60
    start_index = int(delta_minutes // 30)
    num_slots = int(scheduled_charge_interval // 30)
    return start_index, num_slots


def get_time_index(current_time: datetime, anchor_start_time: datetime) -> int:
    """
    Convert absolute time into 30-min slot index relative to anchor_start_time.
    """
    return max(
        0,
        int((current_time - anchor_start_time).total_seconds() // (SLOT_MINUTES * 60))
    )


def apply_charge_window(
    flags: list[bool],
    start_index: int,
    num_slots: int,
    mode: str,
    state: str
) -> None:
    """
    Mutates charging flags in-place.
    mode can be 'schedule' or 'override'.
    """
    if mode == "override":
        # For override, we want to set the flags to True regardless of their previous state
        for i in range(start_index, min(start_index + num_slots, len(flags))):
            if state == "start":
                flags[i] = True
            else:
                flags[i] = False
    elif mode == "schedule":
        # For schedule, we only want to set the flags to True
        for i in range(start_index, min(start_index + num_slots, len(flags))):
            if state == "start":
                flags[i] = True
            elif state == "stop":
                flags[i] = False


def compute_soc(
    initial_soc: float,
    charging_flags: list[bool],
    charge_increment_per_slot: float,

) -> list[float]:
    """
    Deterministic SOC evolution from charging flags.
    Computing the SOC based on the charging flags, initial SOC, and charge increment per slot. 
    """
    socs = [initial_soc]

    for i in range(1, len(charging_flags)):
        next_soc = socs[i - 1]

        if charging_flags[i - 1]:
            # We cannot exceed 100% SOC, so we take the min of the calculated SOC and 1.0
            next_soc = min(1.0, next_soc + charge_increment_per_slot)

        socs.append(next_soc)

    return socs
