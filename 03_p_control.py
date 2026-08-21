import time

from room_simulator import RoomSimulator

TARGET_TEMPERATURE = 25.0
KP = 15.0

# room_simulator.pyの既定値（heater_gain=0.01）は熱損失係数（0.05）に対して
# ヒーターの効きが弱すぎるため、Kp=2〜30の範囲では理論上どれだけ大きく
# しても振動が起きない（単調に収束するだけ）。ここでKpの効果（振動しやすく
# なる様子）を観察できるよう、このファイルではヒーターの効きを少し強めに
# 設定している。room_simulator.py自体は変更していない。
HEATER_GAIN = 0.05


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


def main() -> None:
    room = RoomSimulator(
        initial_temperature=18.0,
        heater_gain=HEATER_GAIN,
        noise_amplitude=0.03,
    )

    for step in range(100):
        error = TARGET_TEMPERATURE - room.temperature
        heater_power = clamp(KP * error, 0.0, 100.0)

        print(
            f"{step:03d}ステップ "
            f"室温={room.temperature:5.2f}℃ "
            f"偏差={error:6.2f} "
            f"出力={heater_power:6.1f}%"
        )

        room.step_power(heater_power)
        time.sleep(0.1)


if __name__ == "__main__":
    main()

# 【Kpを変更して比較する際の目安】
# KP = 2.0 〜 15.0 ：目標温度に届かず、定常偏差が残ったまま収束する
#                     （Kpが大きいほど定常偏差は小さくなる）
# KP = 30.0         ：目標温度を一瞬わずかに超えてから収束する
#                     （表11の「大きい：条件によっては振動しやすい」を再現）
