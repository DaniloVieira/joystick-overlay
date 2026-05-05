import json
import os
import uuid
from pathlib import Path
from typing import Any


_DEFAULT_CONFIG: dict[str, Any] = {
    "version": 2,
    "overlay": {
        "opacity": 0.9,
        "bg_alpha": 255,
        "locked": False,
        "hotkey": "",
    },
    "elements": [],
    "presets": {},
}


def _config_path() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = base / "JoystickOverlay"
    path.mkdir(parents=True, exist_ok=True)
    return path / "config.json"


class ConfigManager:
    def __init__(self) -> None:
        self.path = _config_path()
        self.data: dict[str, Any] = self._load()

    # --- I/O ---

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return dict(_DEFAULT_CONFIG)
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # garante chaves obrigatórias ausentes em configs antigas
            for k, v in _DEFAULT_CONFIG.items():
                data.setdefault(k, v)
            return data
        except (json.JSONDecodeError, OSError):
            return dict(_DEFAULT_CONFIG)

    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def reload(self) -> None:
        self.data = self._load()

    # --- helpers de elementos ---

    def add_element(self, element_dict: dict[str, Any]) -> None:
        if "id" not in element_dict:
            element_dict["id"] = str(uuid.uuid4())
        self.data["elements"].append(element_dict)
        self.save()

    def update_element(self, element_dict: dict[str, Any]) -> None:
        eid = element_dict["id"]
        elements = self.data["elements"]
        for i, el in enumerate(elements):
            if el.get("id") == eid:
                elements[i] = element_dict
                break
        self.save()

    def remove_element(self, element_id: str) -> None:
        self.data["elements"] = [
            el for el in self.data["elements"] if el.get("id") != element_id
        ]
        self.save()

    def update_element_position(self, element_id: str, x: int, y: int) -> None:
        for el in self.data["elements"]:
            if el.get("id") == element_id:
                el["x"] = x
                el["y"] = y
                break
        self.save()

    # --- presets ---

    def list_presets(self) -> list[str]:
        return sorted(self.data.get("presets", {}).keys())

    def save_preset(self, name: str) -> None:
        import copy
        self.data.setdefault("presets", {})[name] = copy.deepcopy(self.data["elements"])
        self.save()

    def load_preset(self, name: str) -> bool:
        import copy
        presets = self.data.get("presets", {})
        if name not in presets:
            return False
        new_elements = copy.deepcopy(presets[name])
        for el in new_elements:
            el["id"] = str(uuid.uuid4())
        self.data["elements"] = new_elements
        self.save()
        return True

    def delete_preset(self, name: str) -> bool:
        presets = self.data.get("presets", {})
        if name not in presets:
            return False
        del presets[name]
        self.save()
        return True

    def rename_preset(self, old_name: str, new_name: str) -> bool:
        presets = self.data.get("presets", {})
        if old_name not in presets or new_name in presets:
            return False
        presets[new_name] = presets.pop(old_name)
        self.save()
        return True

    # --- overlay settings ---

    @property
    def opacity(self) -> float:
        return float(self.data["overlay"].get("opacity", 0.9))

    @opacity.setter
    def opacity(self, value: float) -> None:
        self.data["overlay"]["opacity"] = max(0.1, min(1.0, value))
        self.save()

    @property
    def bg_alpha(self) -> int:
        return int(self.data["overlay"].get("bg_alpha", 255))

    @bg_alpha.setter
    def bg_alpha(self, value: int) -> None:
        self.data["overlay"]["bg_alpha"] = max(0, min(255, value))
        self.save()

    @property
    def locked(self) -> bool:
        return bool(self.data["overlay"].get("locked", False))

    @locked.setter
    def locked(self, value: bool) -> None:
        self.data["overlay"]["locked"] = value
        self.save()

    @property
    def hotkey(self) -> str:
        return str(self.data["overlay"].get("hotkey", ""))

    @hotkey.setter
    def hotkey(self, value: str) -> None:
        self.data["overlay"]["hotkey"] = value
        self.save()
