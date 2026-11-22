class AIServiceUnavailable(Exception):
    """Gemini could not give a usable answer, so a fallback should run instead."""
