import logging
import requests
from datetime import timedelta
from homeassistant.helpers import discovery
from homeassistant.helpers.event import track_time_interval

_LOGGER = logging.getLogger(__name__)

DOMAIN = "poolcop"
CONF_API_KEY = "api_key"

TOKEN_URL = "https://poolcopilot.com/api/v1/token"
STATUS_URL = "https://poolcopilot.com/api/v1/status"
COMMAND_URL = "https://poolcopilot.com/api/v1/command"

TOKEN_REFRESH_INTERVAL = timedelta(minutes=15)

class PoolCopApi:
    def __init__(self, api_key):
        self.api_key = api_key
        self.token = None

    def fetch_token(self):
        """Fetch a new token from the PoolCop API."""
        try:
            payload = {'APIKEY': self.api_key}
            headers = {'Content-Type': 'application/x-www-form-urlencoded'}
            response = requests.post(TOKEN_URL, data=payload, headers=headers)
            if response.status_code == 200:
                result = response.json()
                self.token = result.get('token')
                _LOGGER.info("Successfully fetched PoolCop token")
                return True
            else:
                _LOGGER.error("Error getting PoolCop token: %s - %s", response.status_code, response.text)
                return False
        except requests.exceptions.RequestException as err:
            _LOGGER.error("Error fetching PoolCop token: %s", err)
            return False

    def get_token(self):
        """Return the current token, refreshing if needed."""
        if not self.token:
            self.fetch_token()
        return self.token

    def get_status(self):
        """Get the current status from the PoolCop API."""
        token = self.get_token()
        if not token:
            return None
        headers = {'Authorization': f'Bearer {token}'}
        try:
            response = requests.get(STATUS_URL, headers=headers)
            if response.status_code == 200:
                return response.json()
            else:
                _LOGGER.error("Error getting PoolCop status: %s - %s", response.status_code, response.text)
                return None
        except requests.exceptions.RequestException as err:
            _LOGGER.error("Error fetching PoolCop status: %s", err)
            return None

    def send_command(self, command, params=None):
        """Send a command to the PoolCop API."""
        token = self.get_token()
        if not token:
            return None
        headers = {'Authorization': f'Bearer {token}'}
        payload = {'command': command}
        if params:
            payload.update(params)
        try:
            response = requests.post(COMMAND_URL, json=payload, headers=headers)
            if response.status_code == 200:
                return response.json()
            else:
                _LOGGER.error("Error sending PoolCop command: %s - %s", response.status_code, response.text)
                return None
        except requests.exceptions.RequestException as err:
            _LOGGER.error("Error sending PoolCop command: %s", err)
            return None

def setup(hass, config):
    """Set up the PoolCop component."""
    api_key = config[DOMAIN].get(CONF_API_KEY)
    if not api_key:
        _LOGGER.error("API key is missing from configuration.yaml")
        return False

    poolcop_api = PoolCopApi(api_key)
    if not poolcop_api.fetch_token():
        _LOGGER.error("Failed to retrieve PoolCop token")
        return False

    hass.data[DOMAIN] = poolcop_api

    def refresh_token(now):
        _LOGGER.debug("Refreshing PoolCop token...")
        poolcop_api.fetch_token()

    track_time_interval(hass, refresh_token, TOKEN_REFRESH_INTERVAL)

    discovery.load_platform(hass, "sensor", DOMAIN, {}, config)
    discovery.load_platform(hass, "select", DOMAIN, {}, config)
    discovery.load_platform(hass, "number", DOMAIN, {}, config)
    discovery.load_platform(hass, "switch", DOMAIN, {}, config)

    return True
