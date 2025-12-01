import logging
import requests
from homeassistant.components.number import NumberEntity

_LOGGER = logging.getLogger(__name__)

DOMAIN = "poolcop"
COMMAND_URL = "https://poolcopilot.com/api/v1/command"

def setup_platform(hass, config, add_entities, discovery_info=None):
    """Set up the PoolCop number entities (for temperature control)."""
    token = hass.data[DOMAIN]["token"]
    if not token:
        _LOGGER.error("No PoolCop token found in hass.data.")
        return

    # Create number entity for temperature control
    entities = [PoolCopTemperatureNumber("poolcop_temperature", token)]
    add_entities(entities, True)

class PoolCopTemperatureNumber(NumberEntity):
    """Representation of a PoolCop temperature control."""

    def __init__(self, name, token):
        self._name = name
        self._token = token
        self._native_value = 28.0  # Default temperature

    @property
    def name(self):
        return self._name

    @property
    def min_value(self):
        return 0.0

    @property
    def max_value(self):
        return 44.0

    @property
    def native_value(self):
        return self._native_value

    async def async_set_native_value(self, value: float) -> None:
        """Set the temperature."""
        result = await self.hass.async_add_executor_job(
            send_poolcop_command, self._token, "temperature", {"value": value}
        )
        if result:
            _LOGGER.info(f"{self._name} set to {value}°C.")
            self._native_value = value
            self.async_write_ha_state()  # Update the state in Home Assistant

def send_poolcop_command(token, command, params):
    """Send a command to the PoolCop system."""
    try:
        headers = {
            'PoolCop-Token': token,
            'Content-Type': 'application/json'
        }
        data = {'command': command, 'params': params}
        response = requests.post(COMMAND_URL, json=data, headers=headers)

        if response.status_code == 200:
            _LOGGER.info(f"Command {command} sent successfully.")
            return response.json()
        else:
            _LOGGER.error("Error sending command: %s - %s", response.status_code, response.text)
            return None
    except requests.exceptions.RequestException as err:
        _LOGGER.error(f"Error sending command: {err}")
        return None
