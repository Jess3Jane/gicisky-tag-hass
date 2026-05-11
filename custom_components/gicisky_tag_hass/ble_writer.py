import asyncio
import logging
import math

from bleak import BleakClient
from bleak_retry_connector import establish_connection, BleakClientWithServiceCache

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant

from .const import REQUEST_CHARACTERISTIC, IMAGE_CHARACTERISTIC

_LOGGER = logging.getLogger(__name__)

NOTIFY_TIMEOUT = 10.0
POST_SUBSCRIBE_DELAY = 0.3


class BleWriterError(Exception):
    pass


class BleWriter:
    def __init__(self, hass: HomeAssistant, address: str):
        self.hass = hass
        self.address = address
        self.block_size: int | None = None
        self.transfer_queue: asyncio.Queue[int | None] = asyncio.Queue()
        self.notify_queue: asyncio.Queue[Exception | None] = asyncio.Queue()

    async def write_image(self, image_data: bytes) -> None:
        _LOGGER.info("write_image %s (%d bytes)", self.address, len(image_data))
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if not device:
            raise BleWriterError(f"BLE device not found: {self.address}")

        client = await establish_connection(
            BleakClientWithServiceCache,
            device,
            f"gicisky-{self.address}",
        )
        _LOGGER.debug("Connected (mtu=%s)", getattr(client, "mtu_size", "?"))

        try:
            await self._negotiate_mtu(client)
            self._dump_services(client)
            await self._start_notify(client)
            await asyncio.sleep(POST_SUBSCRIBE_DELAY)

            try:
                await self._request_block_size(client)
                await self._request_write_screen(client, len(image_data))
                await self._request_start_transfer(client)
                await self._handle_transfer(client, image_data)
            finally:
                await self._stop_notify(client)
        finally:
            await client.disconnect()

        _LOGGER.info("Image transfer complete for %s", self.address)

    def _dump_services(self, client: "BleakClient") -> None:
        if not _LOGGER.isEnabledFor(logging.DEBUG):
            return
        try:
            services = client.services
        except Exception as e:
            _LOGGER.debug("Could not get services: %s", e)
            return
        for service in services:
            _LOGGER.debug("svc %s", service.uuid)
            for char in service.characteristics:
                _LOGGER.debug(
                    "  char %s props=%s",
                    char.uuid,
                    ",".join(char.properties),
                )

    async def _negotiate_mtu(self, client: "BleakClient") -> None:
        backend = getattr(client, "_backend", None)
        if backend is None or backend.__class__.__name__ != "BleakClientBlueZDBus":
            return
        if getattr(client, "mtu_size", 0) and client.mtu_size > 23:
            return
        try:
            await backend._acquire_mtu()
            _LOGGER.debug("MTU negotiated: %s", client.mtu_size)
        except Exception as e:
            _LOGGER.debug("MTU negotiation failed (continuing): %s", e)

    async def _start_notify(self, client: "BleakClient") -> None:
        def notify_handler(_sender, data):
            try:
                self._handle_notification(bytes(data))
            except Exception as e:
                _LOGGER.error("Error handling notification: %s", e)

        await client.start_notify(REQUEST_CHARACTERISTIC, notify_handler)

    def _handle_notification(self, data: bytes) -> None:
        _LOGGER.debug("notify: %s", data.hex())

        if data[0] == 0x01:
            if len(data) == 3:
                self.block_size = int.from_bytes(data[1:], "little")
            self.notify_queue.put_nowait(None)

        elif data[0] == 0x02:
            if data[1] != 0x00:
                self.notify_queue.put_nowait(
                    BleWriterError(f"Write screen error: {data[1]}")
                )
            else:
                self.notify_queue.put_nowait(None)

        elif data[0] == 0x04:
            if data[1] != 0x00:
                self.notify_queue.put_nowait(
                    BleWriterError(f"Write cancel error: {data[1]}")
                )
            else:
                self.notify_queue.put_nowait(None)

        elif data[0] == 0x05:
            if data[1] == 0x00:
                block_num = int.from_bytes(data[2:6], "little")
                self.transfer_queue.put_nowait(block_num)
                self.notify_queue.put_nowait(None)
            elif data[1] == 0x08:
                self.transfer_queue.put_nowait(None)
                self.notify_queue.put_nowait(None)
            else:
                self.notify_queue.put_nowait(
                    BleWriterError(f"Image transfer error: {data[1]}")
                )

        else:
            _LOGGER.debug("Unknown notification opcode: %s", data.hex())
            self.notify_queue.put_nowait(None)

    async def _stop_notify(self, client: "BleakClient") -> None:
        try:
            await client.stop_notify(REQUEST_CHARACTERISTIC)
        except Exception as e:
            _LOGGER.debug("stop_notify failed (ignored): %s", e)

    async def _send_request(
        self, client: "BleakClient", data: bytes | list[int]
    ) -> None:
        if not isinstance(data, bytes):
            data = bytes(data)
        _LOGGER.debug("req: %s", data.hex())
        await client.write_gatt_char(REQUEST_CHARACTERISTIC, data, response=True)
        try:
            result = await asyncio.wait_for(
                self.notify_queue.get(), timeout=NOTIFY_TIMEOUT
            )
        except asyncio.TimeoutError as e:
            raise BleWriterError("Timeout waiting for device response") from e
        if result is not None:
            raise result

    async def _send_write(self, client: "BleakClient", data: bytes) -> None:
        assert self.block_size is not None and len(data) <= self.block_size
        await client.write_gatt_char(IMAGE_CHARACTERISTIC, data, response=True)

    async def _request_block_size(self, client: "BleakClient") -> None:
        await self._send_request(client, [0x01])

    async def _request_write_screen(self, client: "BleakClient", size: int) -> None:
        assert self.block_size is not None
        await self._send_request(
            client, [0x02, *size.to_bytes(4, "little"), 0x00, 0x00, 0x00]
        )

    async def _request_start_transfer(self, client: "BleakClient") -> None:
        await self._send_request(client, [0x03])

    async def _handle_transfer(
        self, client: "BleakClient", image_data: bytes
    ) -> None:
        while True:
            block = await self.transfer_queue.get()
            if block is None:
                return
            await self._send_image_block(client, image_data, block)

    async def _send_image_block(
        self, client: "BleakClient", image_data: bytes, part: int
    ) -> None:
        assert self.block_size is not None
        img_block_size = self.block_size - 4
        num_parts = math.ceil(len(image_data) / img_block_size)

        if part >= num_parts:
            _LOGGER.error("Block %d out of range (max %d)", part, num_parts)
            return

        _LOGGER.debug("send block %d/%d", part + 1, num_parts)

        start = part * img_block_size
        end = start + img_block_size
        image_block = image_data[start:end]

        message = bytes([*part.to_bytes(4, "little"), *image_block])
        await self._send_write(client, message)
