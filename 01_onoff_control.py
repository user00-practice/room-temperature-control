import time

from room_simulator import RoomSimulator

TARGET_TEMPERATURE = 25.0


def main() -> None:
    room = RoomSimulator(initial_temperature=18.0, noise_amplitude=0.05)

    for step in range(60):
        heater_on = room.temperature < TARGET_TEMPERATURE

        print(
            f"{step:02d}ステップ "
            f"室温={room.temperature:5.2f}℃ "
            f"ヒーター={'ON ' if heater_on else 'OFF'}"
        )

        room.step_bool(heater_on)
        time.sleep(0.1)


if __name__ == "__main__":
    main()
