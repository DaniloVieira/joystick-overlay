from __future__ import annotations

import ctypes
import ctypes.wintypes as wt

from platform_adapters.joystick_port import JoystickPort

_winmm = ctypes.windll.winmm
_JOYERR_NOERROR = 0
_JOY_RETURNALL = 0xFF


class _JOYCAPSW(ctypes.Structure):
    _fields_ = [
        ("wMid", wt.WORD), ("wPid", wt.WORD),
        ("szPname", ctypes.c_wchar * 32),
        ("wXmin", wt.UINT), ("wXmax", wt.UINT),
        ("wYmin", wt.UINT), ("wYmax", wt.UINT),
        ("wZmin", wt.UINT), ("wZmax", wt.UINT),
        ("wNumButtons", wt.UINT), ("wPeriodMin", wt.UINT), ("wPeriodMax", wt.UINT),
        ("wRmin", wt.UINT), ("wRmax", wt.UINT),
        ("wUmin", wt.UINT), ("wUmax", wt.UINT),
        ("wVmin", wt.UINT), ("wVmax", wt.UINT),
        ("wCaps", wt.UINT), ("wMaxAxes", wt.UINT),
        ("wNumAxes", wt.UINT), ("wMaxButtons", wt.UINT),
        ("szRegKey", ctypes.c_wchar * 32),
        ("szOEMVxD", ctypes.c_wchar * 260),
    ]


class _JOYINFOEX(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD), ("dwFlags", wt.DWORD),
        ("dwXpos", wt.DWORD), ("dwYpos", wt.DWORD), ("dwZpos", wt.DWORD),
        ("dwRpos", wt.DWORD), ("dwUpos", wt.DWORD), ("dwVpos", wt.DWORD),
        ("dwButtons", wt.DWORD), ("dwButtonNumber", wt.DWORD),
        ("dwPOV", wt.DWORD), ("dwReserved1", wt.DWORD), ("dwReserved2", wt.DWORD),
    ]


def _normalize(val: int, mn: int, mx: int) -> float:
    if mx == mn:
        return 0.0
    return max(-1.0, min(1.0, (val - mn) / (mx - mn) * 2.0 - 1.0))


class Win32JoystickAdapter(JoystickPort):
    MAX_DEVICES = 16

    def guid_for_index(self, index: int) -> str:
        return f"winmm-joystick-{index}"

    def enumerate(self) -> list[dict]:
        result = []
        for i in range(self.MAX_DEVICES):
            caps = self._get_caps(i)
            if caps is not None:
                result.append({
                    "name": caps.szPname or f"Joystick {i + 1}",
                    "guid": self.guid_for_index(i),
                    "index": i,
                    "num_axes": int(caps.wNumAxes),
                    "num_buttons": int(caps.wNumButtons),
                })
        return result

    def read_state(self, index: int) -> dict | None:
        caps = self._get_caps(index)
        if caps is None:
            return None
        info = self._read_info(index)
        if info is None:
            return None
        axes = {
            0: _normalize(info.dwXpos, caps.wXmin, caps.wXmax),
            1: _normalize(info.dwYpos, caps.wYmin, caps.wYmax),
            2: _normalize(info.dwZpos, caps.wZmin, caps.wZmax),
            3: _normalize(info.dwRpos, caps.wRmin, caps.wRmax),
            4: _normalize(info.dwUpos, caps.wUmin, caps.wUmax),
            5: _normalize(info.dwVpos, caps.wVmin, caps.wVmax),
        }
        buttons = {i: bool(info.dwButtons & (1 << i)) for i in range(int(caps.wNumButtons))}
        return {"axes": axes, "buttons": buttons}

    def _get_caps(self, index: int) -> _JOYCAPSW | None:
        caps = _JOYCAPSW()
        if _winmm.joyGetDevCapsW(index, ctypes.byref(caps), ctypes.sizeof(caps)) == _JOYERR_NOERROR:
            return caps
        return None

    def _read_info(self, index: int) -> _JOYINFOEX | None:
        info = _JOYINFOEX()
        info.dwSize = ctypes.sizeof(info)
        info.dwFlags = _JOY_RETURNALL
        if _winmm.joyGetPosEx(index, ctypes.byref(info)) == _JOYERR_NOERROR:
            return info
        return None
