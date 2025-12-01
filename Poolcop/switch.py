import logging
import requests
from homeassistant.components.switch import SwitchEntity

_LOGGER = logging.getLogger(__name__)

DOMAIN = "poolcop"
COMMAND_URL = "https://poolcopilot.com/api/v1/command"

def setup_platform(hass, config, add_entities, discovery_info=None):
    """Set up the PoolCop thermostat switch."""
    token = hass.data[DOMAIN]["token"]
    if not token:
        _LOGGER.error("No PoolCop token found in hass.data.")
        return

    # Create thermostat on/off switch
    entities = [PoolCopThermostatSwitch("poolcop_thermostat", token)]
    add_entities(entities, True)

class PoolCopThermostatSwitch(SwitchEntity):
    """Representation of a PoolCop thermostat on/off switch."""

    def __init__(self, name, token):
        self._name = name
        self._token = token
        self._state = False

    @property
    def name(self):
        return self._name

    @property
    def is_on(self):
        return self._state

    def turn_on(self, **kwargs):
        """Turn the thermostat on."""
        result = self.send_poolcop_command("thermostat/1")
        if result and result.get('success'):
            _LOGGER.info(f"{self._name} thermostat turned on.")
            self._state = True
            self.schedule_update_ha_state()
        else:
            _LOGGER.error(f"Failed to turn on {self._name}. Result: {result}")

    def turn_off(self, **kwargs):
        """Turn the thermostat off."""
        result = self.send_poolcop_command("thermostat/0")
        if result and result.get('success'):
            _LOGGER.info(f"{self._name} thermostat turned off.")
            self._state = False
            self.schedule_update_ha_state()
        else:
            _LOGGER.error(f"Failed to turn off {self._name}. Result: {result}")

    def send_poolcop_command(self, command):
        """Send command to the PoolCop API."""
        url = f"{COMMAND_URL}/{command}/"
        headers = {'PoolCop-Token': self._token}
        try:
            response = requests.post(url, headers=headers)
            _LOGGER.debug(f"Response status code: {response.status_code}")
            _LOGGER.debug(f"Response headers: {response.headers}")
            _LOGGER.debug(f"Response text: '{response.text}'")

            response.raise_for_status()  # Raise an HTTPError for bad responses

            # Assume success if status code is 200 or 204
            if response.status_code in [200, 204]:
                _LOGGER.info(f"Command {command} executed successfully.")
                return {'success': True}
            else:
                _LOGGER.error(f"Unexpected status code {response.status_code} for command {command}.")
                return {'success': False}
        except requests.RequestException as e:
            _LOGGER.error(f"Error sending command {command}: {e}")
            return None
