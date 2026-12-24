"""Canonical action map shared by the Windows reader integration."""

KEY_ACTIONS = {
    0x44: "detail",       # Ctrl+Alt+D
    0x53: "summary",      # Ctrl+Alt+S
    0x52: "repeat",       # Ctrl+Alt+R
    0x57: "decision",     # Ctrl+Alt+W
    0x43: "review-resume",# Ctrl+Alt+C
    0x51: "review-prev",  # Ctrl+Alt+Q
    0x45: "review-next",  # Ctrl+Alt+E
    0x46: "next",         # Ctrl+Alt+F, Shift goes back
}


def action_for(vk_code: int) -> str | None:
    return KEY_ACTIONS.get(vk_code)
