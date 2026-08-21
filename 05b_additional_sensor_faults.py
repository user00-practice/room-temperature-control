"""
【第5回 発展演習の解答例】「追加する異常例」に対応したセンサー・検出ロジック。

05_sensor_fault_and_log.pyが扱う異常は「範囲外の数値」（-999, 999）だけだが、
シナリオ資料の「追加する異常例」ではこれに加えて次の4種類を扱う。

    - -999 / 999            … 既存のVirtualSensorと同じ（範囲チェックで検出可）
    - None                  … センサーが値を返せない（断線・通信タイムアウト想定）
    - 文字列                 … 数値化できないデータが来た場合
    - 一定回数同じ値が続く    … センサーが固着し、値が更新されなくなった場合

None・文字列は「型が違う」ため、validate_temperature()の数値比較（
not -20 <= value <= 80）にそのまま渡すとTypeErrorになってしまう（SensorError
ではないので安全停止のロジックに引っかからない）。そのため、範囲チェックの前に
型を確認する必要がある。

一定回数同じ値が続く異常は、単発の値だけでは判定できない（値そのものは範囲内
なので）。そこで直近の値を記憶しておき、同じ値が何回続いたかを数える別ロジック
（StuckSensorDetector）を用意する。

room_simulator.pyは変更していない。ExtendedVirtualSensorはVirtualSensorを
継承して、このファイルの中だけで異常パターンを追加している。

実行方法：
    python 05b_additional_sensor_faults.py
"""

import csv
import random
from datetime import datetime
from pathlib import Path

from room_simulator import RoomSimulator, SensorError, VirtualSensor, validate_temperature

TARGET_TEMPERATURE = 25.0
LOG_FILE = Path("temperature_log_extended.csv")

NONE_PROBABILITY = 0.03
STRING_PROBABILITY = 0.03
STUCK_PROBABILITY = 0.03
STUCK_DURATION = 6          # 固着が何ステップ続くか
STUCK_DETECT_THRESHOLD = 4  # 何回連続で同じ値が続いたら「固着」と判定するか


class ExtendedVirtualSensor(VirtualSensor):
    """VirtualSensorに、None・文字列・値の固着という3種類の異常を追加する。"""

    def __init__(
        self,
        fault_probability: float = 0.05,
        fault_values: tuple[float, ...] = (-999.0, 999.0),
        none_probability: float = NONE_PROBABILITY,
        string_probability: float = STRING_PROBABILITY,
        stuck_probability: float = STUCK_PROBABILITY,
        stuck_duration: int = STUCK_DURATION,
    ) -> None:
        super().__init__(fault_probability=fault_probability, fault_values=fault_values)
        self.none_probability = none_probability
        self.string_probability = string_probability
        self.stuck_probability = stuck_probability
        self.stuck_duration = stuck_duration
        self._stuck_remaining = 0
        self._stuck_value: float | None = None

    def read(self, true_temperature: float):
        # 固着中は、実際の室温が変化していても同じ値を返し続ける
        if self._stuck_remaining > 0:
            self._stuck_remaining -= 1
            return self._stuck_value

        roll = random.random()

        if roll < self.none_probability:
            return None
        roll -= self.none_probability

        if roll < self.string_probability:
            return "ERR"
        roll -= self.string_probability

        if roll < self.stuck_probability:
            self._stuck_value = true_temperature
            self._stuck_remaining = self.stuck_duration - 1
            return self._stuck_value

        # 上記のどれにも該当しなければ、既存のVirtualSensor（-999/999や正常値）
        return super().read(true_temperature)


class StuckSensorDetector:
    """同じ値がしきい値回数以上続いたら固着とみなす。"""

    def __init__(self, threshold: int = STUCK_DETECT_THRESHOLD) -> None:
        self.threshold = threshold
        self._last_value: float | None = None
        self._repeat_count = 0

    def check(self, value: float) -> bool:
        if value == self._last_value:
            self._repeat_count += 1
        else:
            self._last_value = value
            self._repeat_count = 1
        return self._repeat_count >= self.threshold


def validate_reading(value) -> None:
    """None・文字列・範囲外の数値をまとめて検証する。"""
    if value is None:
        raise SensorError("センサー異常値: 値が取得できません（None）")
    if not isinstance(value, (int, float)):
        raise SensorError(f"センサー異常値: 数値以外の値です（{value!r}）")
    validate_temperature(value)  # -999, 999などの範囲外はここで検出


def format_for_log(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return f"{value:.2f}"
    return str(value)


def append_log(measured, heater_on: bool, status: str) -> None:
    new_file = not LOG_FILE.exists()

    with LOG_FILE.open("a", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)

        if new_file:
            writer.writerow(["日時", "温度", "ヒーター", "状態"])

        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            format_for_log(measured),
            "ON" if heater_on else "OFF",
            status,
        ])


def main() -> None:
    room = RoomSimulator(initial_temperature=18.0, noise_amplitude=0.05)
    sensor = ExtendedVirtualSensor()
    stuck_detector = StuckSensorDetector()
    heater_on = False

    for step in range(150):
        measured = sensor.read(room.temperature)

        try:
            validate_reading(measured)

            # 型・範囲は正常でも、同じ値が続いていれば固着とみなして異常扱いにする
            if stuck_detector.check(measured):
                raise SensorError(
                    f"センサー異常値: 値が固着しています"
                    f"（{measured:.2f}が{stuck_detector._repeat_count}回連続）"
                )

            heater_on = measured < TARGET_TEMPERATURE
            status = "正常"

            print(
                f"{step:03d}ステップ "
                f"温度={measured:5.2f}℃ "
                f"ヒーター={'ON ' if heater_on else 'OFF'} "
                f"{status}"
            )

            room.step_bool(heater_on)

        except SensorError as error:
            heater_on = False
            status = "安全停止"

            print(f"{step:03d}ステップ {error} → ヒーターOFF")

            # 安全停止中もヒーターはOFFのまま室温は自然に変化させる
            room.step_bool(False)

        append_log(measured, heater_on, status)


if __name__ == "__main__":
    main()
