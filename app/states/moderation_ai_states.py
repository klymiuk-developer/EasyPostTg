from aiogram.fsm.state import State, StatesGroup


class ModerationAiStates(StatesGroup):
    """Ожидание пользовательской инструкции для одной попытки AI в модерации."""
    waiting_paraphrase_custom_instruction = State()