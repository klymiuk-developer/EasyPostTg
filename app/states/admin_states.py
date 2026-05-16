from aiogram.fsm.state import State, StatesGroup


class AdminStates(StatesGroup):
    waiting_for_route_name = State()
    waiting_for_source_channel = State()
    waiting_for_target_channel = State()
    waiting_for_route_ai_prompt = State()