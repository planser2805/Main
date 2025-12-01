import logging
import requests
from datetime import timedelta
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    CoordinatorEntity,
)

_LOGGER = logging.getLogger(__name__)

DOMAIN = "poolcop"
STATUS_URL = "https://poolcopilot.com/api/v1/status"


def fetch_poolcop_data(token):
    """Fetch the PoolCop data using the token."""
    try:
        headers = {
            'PoolCop-Token': token,
            'X-PoolCopilot-Lang': 'en',
            'User-Agent': 'HomeAssistantPoolCop/1.0',
            'Accept': 'application/json'
        }
        response = requests.get(STATUS_URL, headers=headers)
        if response.status_code == 200:
            return response.json()
        else:
            _LOGGER.error("Error fetching PoolCop data: %s - %s", response.status_code, response.text)
            return None
    except requests.exceptions.RequestException as err:
        _LOGGER.error("Error fetching PoolCop data: %s", err)
        return None


async def async_setup_platform(hass, config, add_entities, discovery_info=None):
    """Set up the PoolCop sensors with periodic update."""
    token = hass.data[DOMAIN]["token"]
    if not token:
        _LOGGER.error("No PoolCop token found in hass.data.")
        return

    # Create a DataUpdateCoordinator that will fetch data every 30 seconds.
    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name="poolcop",
        update_method=lambda: hass.async_add_executor_job(fetch_poolcop_data, token),
        update_interval=timedelta(seconds=30),
    )

    # Perform the first data refresh.
    await coordinator.async_refresh()

    # Define sensor descriptions with a key path to extract the value.
    sensor_descriptions = [
        {
            "name": "poolcop_water_temperature",
            "path": ["PoolCop", "temperature", "water"],
            "unit": "°C",
        },
        {
            "name": "poolcop_air_temperature",
            "path": ["PoolCop", "temperature", "air"],
            "unit": "°C",
        },
        {
            "name": "poolcop_ph_level",
            "path": ["PoolCop", "pH"],
            "unit": None,
        },
        {
            "name": "poolcop_orp_level",
            "path": ["PoolCop", "orp"],
            "unit": "Chloor",
        },
        {
            "name": "poolcop_pressure",
            "path": ["PoolCop", "pressure"],
            "unit": "Bar",
        },
        {
            "name": "poolcop_pump_status",
            "path": ["PoolCop", "status", "pump"],
            "unit": None,
        },
        {
            "name": "poolcop_valve_position",
            "path": ["PoolCop", "status", "valveposition"],
            "unit": None,
        },
        {
            "name": "poolcop_pump_speed",
            "path": ["PoolCop", "status", "pumpspeed"],
            "unit": None,
        },
        {
            "name": "poolcop_water_level",
            "path": ["PoolCop", "waterlevel"],
            "unit": None,
        },
        {
            "name": "poolcop_ioniser_status",
            "path": ["PoolCop", "ioniser"],
            "unit": None,
        },
        {
            "name": "poolcop_voltage",
            "path": ["PoolCop", "voltage"],
            "unit": "V",
        },
    ]

    entities = []
    for desc in sensor_descriptions:
        entities.append(
            PoolCopSensor(coordinator, desc["name"], desc["path"], desc["unit"])
        )

    # Optioneel: maak ook entiteiten voor aux-sensoren, timers en alerts
    # Als in de initiële data al aux, timers of alerts aanwezig zijn, maak dan entiteiten
    data = coordinator.data
    if data and "PoolCop" in data:
        if "aux" in data["PoolCop"]:
            for aux in data["PoolCop"]["aux"]:
                # Gebruik de aux sensor ID als sleutel om de status later te vinden.
                entities.append(
                    PoolCopSensor(coordinator, f"poolcop_auxiliary_{aux['id']}",
                                  ["PoolCop", "aux", aux["id"]], None, is_aux=True)
                )
        if "timers" in data["PoolCop"]:
            for timer, timer_data in data["PoolCop"]["timers"].items():
                entities.append(
                    PoolCopSensor(coordinator, f"poolcop_timer_{timer}_enabled",
                                  ["PoolCop", "timers", timer, "enabled"], None)
                )
                entities.append(
                    PoolCopSensor(coordinator, f"poolcop_timer_{timer}_start",
                                  ["PoolCop", "timers", timer, "start"], None)
                )
                entities.append(
                    PoolCopSensor(coordinator, f"poolcop_timer_{timer}_stop",
                                  ["PoolCop", "timers", timer, "stop"], None)
                )
        if "alerts" in data["PoolCop"] and data["PoolCop"]["alerts"]:
            alert = data["PoolCop"]["alerts"][0]
            entities.append(
                PoolCopSensor(coordinator, f"poolcop_alert_{alert['name']}",
                              ["PoolCop", "alerts", 0, "date"], None)
            )

    add_entities(entities)


class PoolCopSensor(CoordinatorEntity, SensorEntity):
    """Representation of a PoolCop sensor that updates every 30 seconds."""

    def __init__(self, coordinator, name, data_path, unit_of_measurement, is_aux=False):
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._name = name
        self._data_path = data_path
        self._unit_of_measurement = unit_of_measurement
        self._is_aux = is_aux

    @property
    def name(self):
        """Return the name of the sensor."""
        return self._name

    @property
    def state(self):
        data = self.coordinator.data
        if data is None:
            return None
        try:
            value = self._extract_value(data, self._data_path)
            if self._name == "poolcop_pressure" and value is not None:
                value = float(value) / 100.0
            return value
        except Exception as err:
            _LOGGER.error("Error extracting value for %s: %s", self._name, err)
            return None

    @property
    def unit_of_measurement(self):
        """Return the unit of measurement."""
        return self._unit_of_measurement

    def _extract_value(self, data, path):
        """Extract the sensor value from data using the given key path.

        For reguliere sensoren doorloop je de dictionary met de sleutels.
        Voor aux-sensoren wordt ervan uitgegaan dat 'aux' een lijst is, dus zoeken we
        naar de entry met het juiste id.
        """
        if self._is_aux:
            aux_id = path[-1]
            for aux in data["PoolCop"]["aux"]:
                if aux["id"] == aux_id:
                    return aux["status"]
            return None
        # Doorloop de opgegeven key path
        for key in path:
            data = data[key]
        return data
