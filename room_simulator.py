"""
room_simulator.py

仮想の部屋（温度センサー・ヒーター・外気温）をまとめたモジュール。

第1回で学ぶ制御システムの基本構成そのものを表している。

    目標温度
       ↓
    制御プログラム ← 現在温度（RoomSimulator.temperature）
       ↓
    ヒーター操作（RoomSimulator.step_bool / step_power）
       ↓
    室温が変化

01〜06、04b、04cの各演習ファイルは、この中身（温度がどう変化するかという
物理モデル）を意識する必要はない。RoomSimulatorを生成し、ヒーターを操作した
結果としての室温を受け取るだけでよい。制御プログラム側で書くのは「ヒーターを
どう操作するか」という制御ロジックだけである。
"""

import random


class RoomSimulator:
    """仮想の部屋（室温）をシミュレーションするクラス。"""

    def __init__(
        self,
        initial_temperature: float = 18.0,
        outside_temperature: float = 15.0,
        heat_loss_coefficient: float = 0.05,
        heater_gain: float = 0.01,
        noise_amplitude: float = 0.0,
    ) -> None:
        self.temperature = initial_temperature
        self.outside_temperature = outside_temperature
        self.heat_loss_coefficient = heat_loss_coefficient
        self.heater_gain = heater_gain
        self.noise_amplitude = noise_amplitude

    def _noise(self) -> float:
        if self.noise_amplitude <= 0:
            return 0.0
        return random.uniform(-self.noise_amplitude, self.noise_amplitude)

    def _heat_loss(self) -> float:
        return (self.outside_temperature - self.temperature) * self.heat_loss_coefficient

    def step_bool(self, heater_on: bool, heater_effect: float = 0.5) -> float:
        """ON/OFF制御・ヒステリシス制御向け。ヒーターは「効果が一定値かゼロか」の二値。"""
        effect = heater_effect if heater_on else 0.0
        self.temperature += effect + self._heat_loss() + self._noise()
        return self.temperature

    def step_power(self, heater_power: float) -> float:
        """P・PI・PID制御向け。ヒーター出力（0〜100%）に比例して温度が変化する。"""
        effect = heater_power * self.heater_gain
        self.temperature += effect + self._heat_loss() + self._noise()
        return self.temperature


class VirtualSensor:
    """一定の確率で異常値を返す仮想温度センサー（第5回で使用）。"""

    def __init__(
        self,
        fault_probability: float = 0.05,
        fault_values: tuple[float, ...] = (-999.0, 999.0),
    ) -> None:
        self.fault_probability = fault_probability
        self.fault_values = fault_values

    def read(self, true_temperature: float) -> float:
        if random.random() < self.fault_probability:
            return random.choice(self.fault_values)
        return true_temperature


class SensorError(Exception):
    """センサーの異常値を検出したときの例外。"""


def validate_temperature(value: float, minimum: float = -20.0, maximum: float = 80.0) -> None:
    if not minimum <= value <= maximum:
        raise SensorError(f"センサー異常値: {value}")
