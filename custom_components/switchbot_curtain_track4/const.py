"""Constants for the SwitchBot Curtain Track 4 integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "switchbot_curtain_track4"

CONF_KEY_ID: Final = "key_id"
CONF_ENCRYPTION_KEY: Final = "encryption_key"

CONF_REVERSE_DIRECTION: Final = "reverse_direction"
CONF_END_TOLERANCE: Final = "end_tolerance"

DEFAULT_REVERSE_DIRECTION: Final = False
# The original YAML version treated SwitchBot position >= 98 as "closed".
DEFAULT_END_TOLERANCE: Final = 2
MAX_END_TOLERANCE: Final = 10

MANUFACTURER: Final = "SwitchBot"
MODEL_NAME: Final = "Curtain Track 4"
