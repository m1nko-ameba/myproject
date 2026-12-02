import time
from modbus_driver import ModbusDriver
from data_processor import DataProcessor


def main():
    print("=== Тест конвейера: Драйвер + Обработчик ===\n")

    driver = ModbusDriver()
    processor = DataProcessor(window_size=3)

    for i in range(5):
        print(f"--- Замер #{i+1} ---")

        raw_data = driver.read_ph()

        processed_data = processor.process(raw_data)

        if processed_data:
            print(f"   Готово: pH = {processed_data['ph_value']}, "
                  f"среднее = {processed_data['moving_avg']}")
        else:
            print(f"   Данные отклонены обработчиком")

        time.sleep(1)

    print("\n=== Итоговая статистика ===")
    stats = processor.get_statistics()
    print(f"Всего замеров: {stats['total_readings']}")
    print(f"Ошибок: {stats['error_count']}")
    print(f"Мин. pH: {stats['min_ph']}")
    print(f"Макс. pH: {stats['max_ph']}")
    print(f"Текущее среднее: {stats['moving_avg']}")

    driver.close()
    print("\nТест завершён.")


if __name__ == "__main__":
    main()