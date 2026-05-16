from aiogram.fsm.state import State, StatesGroup


class AiTextStates(StatesGroup):
    waiting_custom_instruction = State()
    waiting_for_text = State()