import time

from room_simulator import RoomSimulator

LOWER_LIMIT = 24.0
UPPER_LIMIT = 26.0


def main() -> None:
    room = RoomSimulator(initial_temperature=18.0, noise_amplitude=0.05)
    heater_on = False

    for step in range(80):
        if room.temperature < LOWER_LIMIT:
            heater_on = True
        elif room.temperature > UPPER_LIMIT:
            heater_on = False

        print(
            f"{step:02d}ステップ "
            f"室温={room.temperature:5.2f}℃ "
            f"ヒーター={'ON ' if heater_on else 'OFF'}"
        )

        room.step_bool(heater_on)
        time.sleep(0.1)


if __name__ == "__main__":
    main()
