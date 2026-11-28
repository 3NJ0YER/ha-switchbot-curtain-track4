"""Config flow for the SwitchBot Curtain Track 4."""

from __future__ import annotations

from collections.abc import Mapping
import logging
import re
from typing import Any

from homeassistant.components import bluetooth
from homeassistant.config_entries import (
    SOURCE_REAUTH,
    SOURCE_RECONFIGURE,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_ADDRESS, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import format_mac
from switchbot import (
    SwitchbotAccountConnectionError,
    SwitchbotApiError,
    SwitchbotAuthenticationError,
)
import voluptuous as vol

from .const import (
    CONF_ENCRYPTION_KEY,
    CONF_END_TOLERANCE,
    CONF_KEY_ID,
    CONF_REVERSE_DIRECTION,
    DEFAULT_END_TOLERANCE,
    DEFAULT_REVERSE_DIRECTION,
    DOMAIN,
    MAX_END_TOLERANCE,
    MODEL_NAME,
)
from .device import SwitchbotCurtainTrack4
from .parser import is_curtain_track_4

_LOGGER = logging.getLogger(__name__)

_KEY_ID_RE = re.compile(r"^[0-9a-fA-F]{2}$")
_KEY_RE = re.compile(r"^[0-9a-fA-F]{32}$")


def _title(address: str) -> str:
    """Return a default title for a device."""
    return f"{MODEL_NAME} {address.replace(':', '')[-4:].upper()}"


class CurtainTrack4ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._address: str | None = None
        self._discovered: dict[str, str] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> CurtainTrack4OptionsFlow:
        """Return the options flow."""
        return CurtainTrack4OptionsFlow()

    # Discovery -----------------------------------------------------------------

    async def async_step_bluetooth(
        self, discovery_info: bluetooth.BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle a device found by Bluetooth discovery."""
        if not is_curtain_track_4(discovery_info.service_data):
            return self.async_abort(reason="not_supported")
        await self.async_set_unique_id(format_mac(discovery_info.address))
        self._abort_if_unique_id_configured()
        self._address = discovery_info.address
        self.context["title_placeholders"] = {"name": _title(self._address)}
        return await self.async_step_encryption_key()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Let the user pick a discovered curtain."""
        if user_input is not None:
            self._address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(format_mac(self._address), raise_on_progress=False)
            self._abort_if_unique_id_configured()
            self.context["title_placeholders"] = {"name": _title(self._address)}
            return await self.async_step_encryption_key()

        current = self._async_current_ids(include_ignore=False)
        for info in bluetooth.async_discovered_service_info(self.hass, connectable=True):
            if (
                format_mac(info.address) in current
                or info.address in self._discovered
                or not is_curtain_track_4(info.service_data)
            ):
                continue
            self._discovered[info.address] = f"{_title(info.address)} ({info.address})"

        if not self._discovered:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(self._discovered)}),
        )

    # Key -------------------------------------------------------------------

    async def async_step_encryption_key(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask how the encryption key should be provided."""
        return self.async_show_menu(
            step_id="encryption_key",
            menu_options=["account", "manual"],
            description_placeholders={"name": _title(self._address or "")},
        )

    async def async_step_account(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Retrieve the key with the SwitchBot account (password is not stored)."""
        errors: dict[str, str] = {}
        assert self._address is not None
        if user_input is not None:
            try:
                key = await SwitchbotCurtainTrack4.async_retrieve_encryption_key(
                    async_get_clientsession(self.hass),
                    self._address,
                    user_input[CONF_USERNAME],
                    user_input[CONF_PASSWORD],
                )
            except SwitchbotAuthenticationError:
                errors["base"] = "auth_failed"
            except SwitchbotAccountConnectionError:
                errors["base"] = "account_cannot_connect"
            except SwitchbotApiError:
                errors["base"] = "key_not_found"
            except Exception:
                _LOGGER.exception("Unexpected error while retrieving the key")
                errors["base"] = "unknown"
            else:
                result = await self._async_finish(
                    key[CONF_KEY_ID], key[CONF_ENCRYPTION_KEY], errors
                )
                if result is not None:
                    return result

        return self.async_show_form(
            step_id="account",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_USERNAME): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.EMAIL, autocomplete="username"
                        )
                    ),
                    vol.Required(CONF_PASSWORD): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD,
                            autocomplete="current-password",
                        )
                    ),
                }
            ),
            errors=errors,
            description_placeholders={"name": _title(self._address)},
        )

    async def async_step_manual(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Enter key id and key by hand."""
        errors: dict[str, str] = {}
        assert self._address is not None
        if user_input is not None:
            key_id = user_input[CONF_KEY_ID].strip()
            key = user_input[CONF_ENCRYPTION_KEY].strip()
            if not _KEY_ID_RE.match(key_id):
                errors[CONF_KEY_ID] = "invalid_key_id"
            elif not _KEY_RE.match(key):
                errors[CONF_ENCRYPTION_KEY] = "invalid_key_format"
            else:
                result = await self._async_finish(key_id.lower(), key.lower(), errors)
                if result is not None:
                    return result

        return self.async_show_form(
            step_id="manual",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_KEY_ID): str,
                    vol.Required(CONF_ENCRYPTION_KEY): selector.TextSelector(
                        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                    ),
                }
            ),
            errors=errors,
            description_placeholders={"name": _title(self._address)},
        )

    async def _async_finish(
        self, key_id: str, key: str, errors: dict[str, str]
    ) -> ConfigFlowResult | None:
        """Check the key against the device and create or update the entry."""
        assert self._address is not None
        ble_device = bluetooth.async_ble_device_from_address(
            self.hass, self._address.upper(), connectable=True
        )
        if ble_device is None:
            errors["base"] = "device_not_reachable"
            return None
        try:
            valid = await SwitchbotCurtainTrack4.verify_encryption_key(ble_device, key_id, key)
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Could not verify the key", exc_info=True)
            errors["base"] = "device_not_reachable"
            return None
        if not valid:
            errors["base"] = "key_rejected"
            return None

        data = {CONF_KEY_ID: key_id, CONF_ENCRYPTION_KEY: key}
        if self.source == SOURCE_REAUTH:
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates=data)
        if self.source == SOURCE_RECONFIGURE:
            return self.async_update_reload_and_abort(
                self._get_reconfigure_entry(), data_updates=data
            )
        return self.async_create_entry(
            title=_title(self._address),
            data={CONF_ADDRESS: self._address, **data},
        )

    # Re-authentication / reconfiguration -------------------------------------

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        """Start re-authentication when the stored key no longer works."""
        self._address = entry_data[CONF_ADDRESS]
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask how to provide a new key."""
        return self.async_show_menu(
            step_id="reauth_confirm",
            menu_options=["account", "manual"],
            description_placeholders={"name": self._get_reauth_entry().title},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Replace the key manually at any time."""
        self._address = self._get_reconfigure_entry().data[CONF_ADDRESS]
        return await self.async_step_encryption_key()


class CurtainTrack4OptionsFlow(OptionsFlow):
    """Options: direction and end position tolerance."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            user_input[CONF_END_TOLERANCE] = int(user_input[CONF_END_TOLERANCE])
            return self.async_create_entry(data=user_input)

        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_REVERSE_DIRECTION,
                        default=options.get(CONF_REVERSE_DIRECTION, DEFAULT_REVERSE_DIRECTION),
                    ): selector.BooleanSelector(),
                    vol.Required(
                        CONF_END_TOLERANCE,
                        default=options.get(CONF_END_TOLERANCE, DEFAULT_END_TOLERANCE),
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=0,
                            max=MAX_END_TOLERANCE,
                            step=1,
                            unit_of_measurement="%",
                            mode=selector.NumberSelectorMode.SLIDER,
                        )
                    ),
                }
            ),
        )
