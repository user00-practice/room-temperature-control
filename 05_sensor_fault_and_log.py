import csv
from datetime import datetime
from pathlib import Path

from room_simulator import RoomSimulator, SensorError, VirtualSensor, validate_temperature

TARGET_TEMPERATURE = 25.0
LOG_FILE = Path("temperature_log.csv")


def append_log(
    measured_temperature: float | None,
    heater_on: bool,
    status: str
) -> None:
    new_file = not LOG_FILE.exists()

    with LOG_FILE.open("a", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)

        if new_file:
            writer.writerow(["日時", "温度", "ヒーター", "状態"])

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "" if measured_temperature is None else f"{measured_temperature:.2f}",
            "ON" if heater_on else "OFF",
            status
        ])


def main() -> None:
    room = RoomSimulator(initial_temperature=18.0, noise_amplitude=0.05)
    sensor = VirtualSensor(fault_probability=0.05)
    heater_on = False

    for step in range(100):
        try:
            measured = sensor.read(room.temperature)
            validate_temperature(measured)

            heater_on = measured < TARGET_TEMPERATURE
            status = "正常"

            print(
                f"{step:03d}ステップ "
                f"温度={measured:5.2f}℃ "
                f"ヒーター={'ON ' if heater_on else 'OFF'} "
                f"{status}"
            )

            append_log(measured, heater_on, status)
            room.step_bool(heater_on)

        except SensorError as error:
            heater_on = False
            status = "安全停止"

            print(f"{step:03d}ステップ {error} → ヒーターOFF")
            append_log(None, heater_on, status)


if __name__ == "__main__":
    main()
