from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    waiting_for_date_time = State()   # ожидание даты/времени
    waiting_for_duration = State()    # ожидание длительности (часы)
    waiting_for_confirmation = State() # подтверждение брони