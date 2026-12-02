from datetime import datetime


class DataProcessor:
    """
    Обработчик сырых данных от pH-метра.
    
    Выполняет:
    1. Валидацию данных (проверка на корректность pH)
    2. Фильтрацию выбросов
    3. Расчет статистики (скользящее среднее)
    4. Формирование записи для БД
    """

    PH_MIN = 3.0
    PH_MAX = 9.0

    def __init__(self, window_size: int = 5):
        """
        Args:
            window_size: размер окна для скользящего среднего
        """
        self.window_size = window_size
        self.readings_buffer = []  
        self.total_readings = 0
        self.error_count = 0

    def process(self, raw_data: dict) -> dict | None:
        """
        Обрабатывает сырые данные от драйвера.
        
        Args:
            raw_data: словарь от ModbusDriver.read_ph()
            
        Returns:
            Обработанный словарь для БД или None если данные невалидны
        """
        if raw_data.get("source") == "error":
            self.error_count += 1
            print(f"[ОБРАБОТЧИК] Ошибка от драйвера: {raw_data.get('error')}")
            return None

        ph_value = raw_data.get("ph_value")

        if ph_value is None:
            print("[ОБРАБОТЧИК] Пропущено: значение pH отсутствует")
            return None

        if not self._is_valid_ph(ph_value):
            print(f"[ОБРАБОТЧИК] Пропущено: pH={ph_value} вне диапазона [{self.PH_MIN}, {self.PH_MAX}]")
            return None

        self.readings_buffer.append(ph_value)
        if len(self.readings_buffer) > self.window_size:
            self.readings_buffer.pop(0)

        self.total_readings += 1

        moving_avg = round(sum(self.readings_buffer) / len(self.readings_buffer), 2)

        processed = {
            "timestamp": raw_data["timestamp"],
            "sensor_id": raw_data["sensor_id"],
            "ph_value": ph_value,
            "raw_value": raw_data["raw_value"],
            "moving_avg": moving_avg,
            "source": raw_data["source"],
            "reading_number": self.total_readings,
            "is_valid": True,
        }

        print(f"[ОБРАБОТЧИК] Замер #{self.total_readings}: "
              f"pH={ph_value}, среднее={moving_avg}")

        return processed

    def _is_valid_ph(self, ph: float) -> bool:
        """Проверка, что значение pH в допустимом диапазоне."""
        return self.PH_MIN <= ph <= self.PH_MAX

    def get_statistics(self) -> dict:
        """Возвращает статистику обработанных данных."""
        if not self.readings_buffer:
            return {"total": 0, "errors": 0, "avg": None, "min": None, "max": None}

        return {
            "total_readings": self.total_readings,
            "error_count": self.error_count,
            "current_buffer": list(self.readings_buffer),
            "moving_avg": round(sum(self.readings_buffer) / len(self.readings_buffer), 2),
            "min_ph": min(self.readings_buffer),
            "max_ph": max(self.readings_buffer),
        }

    def reset(self):
        """Сброс буфера и счетчиков."""
        self.readings_buffer.clear()
        self.total_readings = 0
        self.error_count = 0



if __name__ == "__main__":
    from modbus_driver import ModbusDriver

    driver = ModbusDriver()
    processor = DataProcessor(window_size=3)

    print("\n=== Тест обработчика ===\n")
    for i in range(7):
        raw = driver.read_ph()
        processed = processor.process(raw)
        if processed:
            print(f"  → Готово к записи в БД: {processed}\n")

    print("\n=== Статистика ===")
    print(processor.get_statistics())

    driver.close()