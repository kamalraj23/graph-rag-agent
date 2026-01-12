# Global debug mode switch
DEBUG_MODE = True

def debug_print(*args, **kwargs):
    """Debug log printing function, only prints when DEBUG_MODE is True"""
    if DEBUG_MODE:
        print(*args, **kwargs)

def set_debug_mode(enabled=True):
    """Set global debug mode

    Args:
        enabled (bool): Whether to enable debug mode
    """
    global DEBUG_MODE
    DEBUG_MODE = enabled

__all__ = [
    'DEBUG_MODE',
    'debug_print',
    'set_debug_mode'
]