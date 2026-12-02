import struct
import random
import time
from datetime import datetime

from pymodbus.client import ModbusSerialClient

import config


class ModbusDriver:
    """
    Драйвер для работы с pH-метром по протоколу Modbus RTU (RS-485).
    
    В режиме симуляции генерирует случайные значения pH в диапазоне 4.0 - 8.0
    (типичный диапазон для молочных продуктов с разными культурами микробов).
    """

    def __init__(self):
        self.client = None
        self.simulation_mode = config.SIMULATION_MODE
        self.sensor_id = "pH_sensor_01"

        if not self.simulation_mode:
            self._connect_real_device()
        else:
            print("[ДРАЙВЕР] Запущен в режиме СИМУЛЯЦИИ")

    def _connect_real_device(self):
        """Подключение к реальному устройству через COM-порт."""
        try:
            self.client = ModbusSerialClient(
                port=config.SERIAL_PORT,
                baudrate=config.BAUD_RATE,
                parity=config.PARITY,
                stopbits=config.STOPBITS,
                bytesize=config.BYTESIZE,
                timeout=config.TIMEOUT,
            )
            if self.client.connect():
                print(f"[ДРАЙВЕР] Подключено к реальному устройству: {config.SERIAL_PORT}")
            else:
                raise ConnectionError("Не удалось подключиться к Modbus устройству")
        except Exception as e:
            print(f"[ДРАЙВЕР] Ошибка подключения: {e}")
            print("[ДРАЙВЕР] Переключаюсь в режим симуляции")
            self.simulation_mode = True

    def read_ph(self) -> dict:
        """
        Читает значение pH с устройства (или генерирует симулированное).
        
        Возвращает словарь:
        {
            "timestamp": str,   # время замера
            "sensor_id": str,   # ID датчика
            "ph_value": float,  # значение pH
            "raw_value": int,   # сырое значение из регистра
            "source": str       # "real" или "simulation"
        }
        """
        timestamp = datetime.now().isoformat()

        if self.simulation_mode:
            return self._simulate_reading(timestamp)
        else:
            return self._read_real_device(timestamp)

    def _read_real_device(self, timestamp: str) -> dict:
        """Чтение реального устройства по Modbus."""
        try:
            result = self.client.read_holding_registers(
                address=config.REGISTER_ADDRESS,
                count=config.REGISTER_COUNT,
                slave=config.SLAVE_ADDRESS,
            )

            if result.isError():
                raise IOError(f"Ошибка чтения регистров: {result}")

            raw_bytes = struct.pack(">HH", *result.registers)
            ph_value = struct.unpack(">f", raw_bytes)[0]

            ph_value = round(ph_value, 2)

            raw_value = result.registers[0]

            print(f"[ДРАЙВЕР] Реальное чтение: pH = {ph_value}")

            return {
                "timestamp": timestamp,
                "sensor_id": self.sensor_id,
                "ph_value": ph_value,
                "raw_value": raw_value,
                "source": "real",
            }

        except Exception as e:
            print(f"[ДРАЙВЕР] Ошибка чтения: {e}")
            return {
                "timestamp": timestamp,
                "sensor_id": self.sensor_id,
                "ph_value": None,
                "raw_value": None,
                "source": "error",
                "error": str(e),
            }

    def _simulate_reading(self, timestamp: str) -> dict:
        """
        Генерация симулированного значения pH.
        
        Моделируем поведение ферментации молока:
        - Начальное значение ~6.7 (свежее молоко)
        - Постепенно снижается из-за деятельности микробов
        - Добавляем небольшой случайный шум
        """
        base_ph = 6.7
        drift = random.uniform(-0.3, 0.05) 
        noise = random.uniform(-0.05, 0.05)  
        ph_value = round(base_ph + drift + noise, 2)

        raw_value = int(ph_value * 100)

        print(f"[ДРАЙВЕР] Симуляция: pH = {ph_value}")

        return {
            "timestamp": timestamp,
            "sensor_id": self.sensor_id,
            "ph_value": ph_value,
            "raw_value": raw_value,
            "source": "simulation",
        }

    def close(self):
        """Закрытие соединения."""
        if self.client and not self.simulation_mode:
            self.client.close()
            print("[ДРАЙВЕР] Соединение закрыто")


if __name__ == "__main__":
    driver = ModbusDriver()
    
    print("\n=== Тест драйвера Modbus ===\n")
    for i in range(5):
        data = driver.read_ph()
        print(f"Замер #{i+1}: {data}")
        time.sleep(1)
    
    driver.close()