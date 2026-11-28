from dataclasses import dataclass, asdict, field
import json
import os


@dataclass
class Config:
    """Manages config.json"""

    #config path
    config_path: str

    #config fields
    chat_hotkey: str = "enter"
    inv_slot1_hotkey: str = "z"

    inv_slot1_upper_left_loc: list = field(default_factory=lambda: [1543, 1415])
    inv_slot1_bottom_right_loc: list = field(default_factory=lambda: [1615, 1433])
    bp_slot1_upper_left_loc: list = field(default_factory=lambda: [1545, 1549])
    bp_slot1_bottom_right_loc: list = field(default_factory=lambda: [1599, 1570])
    bp_slot3_bottom_right_loc: list = field(default_factory=lambda: [1823, 1579])

    gold_upper_left_loc: list = field(default_factory=lambda: [2137, 1533])
    gold_bottom_right_loc: list = field(default_factory=lambda: [2230, 1566])

    def save(self) -> None:
        """Writes config to file"""
        config_data = asdict(self)

        # don't save config_path inside JSON
        config_data.pop("config_path", None)

        os.makedirs(os.path.dirname(self.config_path) or ".", exist_ok=True)

        with open(self.config_path, "w") as f:
            json.dump(config_data, f, indent=4)

    def load(self) -> None:
        """
        Loads config from file.
        If file does not exist → creates one.
        """
        try:
            with open(self.config_path, "r") as f:
                data = json.load(f)

            for k, v in data.items():
                setattr(self, k, v)

        except FileNotFoundError:
            self.save()