import logging
import requests
from homeassistant.components.select import SelectEntity

_LOGGER = logging.getLogger(__name__)

DOMAIN = "poolcop"
COMMAND_URL = "https://poolcopilot.com/api/v1/command"

def setup_platform(hass, config, add_entities, discovery_info=None):
    """Set up the PoolCop select entities."""
    token = hass.data[DOMAIN]["token"]
    if not token:
        _LOGGER.error("No PoolCop token found in hass.data.")
        return

    # Create select entities for pump speed and valve position
    entities = [
        PoolCopPumpSpeedSelect("poolcop_pump_speed", token),
        PoolCopValveSelect("poolcop_valve_position", token),
    ]
    add_entities(entities, True)

class PoolCopPumpSpeedSelect(SelectEntity):
    """Representation of a PoolCop pump speed selector."""

    def __init__(self, name, token):
        self._name = name
        self._current_option = "30%"
        self._options = ["30%", "60%", "100%"]
        self._token = token

    @property
    def name(self):
        return self._name

    @property
    def current_option(self):
        return self._current_option

    @property
    def options(self):
        return self._options

    def select_option(self, option):
        self._current_option = option
        set_pump_speed(self._token, option)

def set_pump_speed(token, speed):
    speed_map = {"30%": 30, "60%": 60, "100%": 100}
    speed_value = speed_map.get(speed, 30)
    url = f"{COMMAND_URL}/pump_speed/{speed_value}/"
    headers = {'PoolCop-Token': token}
    try:
        response = requests.post(url, headers=headers)
        response.raise_for_status()
    except requests.RequestException as e:
        _LOGGER.error(f"Error setting pump speed: {e}")

class PoolCopValveSelect(SelectEntity):
    """Representation of a PoolCop valve position selector."""

    def __init__(self, name, token):
        self._name = name
        self._current_option = "Position 1"
        self._options = ["Position 1", "Position 2", "Position 3", "Position 4", "Position 5", "Position 6"]
        self._token = token

    @property
    def name(self):
        return self._name

    @property
    def current_option(self):
        return self._current_option

    @property
    def options(self):
        return self._options

    def select_option(self, option):
        self._current_option = option
        set_valve_position(self._token, option)

def set_valve_position(token, position):
    position_map = {
        "Position 1": 1,
        "Position 2": 2,
        "Position 3": 3,
        "Position 4": 4,
        "Position 5": 5,
        "Position 6": 6
    }
    position_value = position_map.get(position, 1)
    url = f"{COMMAND_URL}/valve/{position_value}/"
    headers = {'PoolCop-Token': token}
    try:
        response = requests.post(url, headers=headers)
        response.raise_for_status()
    except requests.RequestException as e:
        _LOGGER.error(f"Error setting valve position: {e}")
