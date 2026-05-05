"""Diagnóstico de controles: testa XInput e API WinMM."""
import ctypes
import ctypes.wintypes as wt
import time

print("=== Diagnóstico de Joystick ===\n")

# --- XInput ---
def _load_xinput():
    for dll in ("xinput1_4", "xinput1_3", "xinput9_1_0"):
        try:
            return ctypes.windll[dll]
        except OSError:
            continue
    return None

class _GP(ctypes.Structure):
    _fields_ = [("wButtons", wt.WORD), ("bLeftTrigger", ctypes.c_ubyte),
                ("bRightTrigger", ctypes.c_ubyte), ("sThumbLX", ctypes.c_short),
                ("sThumbLY", ctypes.c_short), ("sThumbRX", ctypes.c_short),
                ("sThumbRY", ctypes.c_short)]

class _STATE(ctypes.Structure):
    _fields_ = [("dwPacketNumber", wt.DWORD), ("Gamepad", _GP)]

xinput = _load_xinput()
print(f"XInput: {'carregado' if xinput else 'NAO disponivel'}")

# --- WinMM ---
winmm = ctypes.windll.winmm
num_devs = winmm.joyGetNumDevs()
print(f"WinMM : {num_devs} slot(s) de joystick\n")

# --- detecção ---
print("Verificando slots XInput (0-3):")
xinput_found = []
for i in range(4):
    if xinput:
        s = _STATE()
        if xinput.XInputGetState(i, ctypes.byref(s)) == 0:
            xinput_found.append(i)
            print(f"  [OK] Slot {i+1} — XInput Controller")
        else:
            print(f"  [ ] Slot {i+1}")

print()

JOYCAPSW_SIZE = 728  # sizeof(JOYCAPSW)

class JOYCAPSW(ctypes.Structure):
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

print(f"Verificando slots WinMM (0-{num_devs - 1}):")
winmm_found = []
for i in range(num_devs):
    caps = JOYCAPSW()
    result = winmm.joyGetDevCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps))
    if result == 0:
        winmm_found.append(i)
        print(f"  [OK] Slot {i} — {caps.szPname} ({caps.wNumAxes} eixos, {caps.wNumButtons} botões)")
    else:
        print(f"  [ ] Slot {i}")

print()

if not xinput_found and not winmm_found:
    print("NENHUM CONTROLE DETECTADO.")
    print("Verifique:")
    print("  • O controle está conectado via USB ou receptor?")
    print("  • Para controles Xbox: o driver foi instalado?")
    print("  • Para controles PS4/PS5: DS4Windows está rodando?")
    raise SystemExit(0)

total = len(xinput_found) + len(winmm_found)
print(f"{total} controle(s) detectado(s). Monitorando por 10 segundos...")
print("Mexa os eixos ou pressione botões para ver os dados.\n")

start = time.time()
last_xi_pkt = {}

JOYINFOEX_SIZE = 52
class JOYINFOEX(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD), ("dwFlags", wt.DWORD),
        ("dwXpos", wt.DWORD), ("dwYpos", wt.DWORD), ("dwZpos", wt.DWORD),
        ("dwRpos", wt.DWORD), ("dwUpos", wt.DWORD), ("dwVpos", wt.DWORD),
        ("dwButtons", wt.DWORD), ("dwButtonNumber", wt.DWORD),
        ("dwPOV", wt.DWORD), ("dwReserved1", wt.DWORD), ("dwReserved2", wt.DWORD),
    ]

JOY_RETURNALL = 0xFF

while time.time() - start < 10:
    for i in xinput_found:
        if xinput:
            s = _STATE()
            if xinput.XInputGetState(i, ctypes.byref(s)) != 0:
                print(f"Ctrl XInput {i+1} desconectado!")
                xinput_found.remove(i)
                continue
            pkt = s.dwPacketNumber
            if last_xi_pkt.get(i) == pkt:
                continue
            last_xi_pkt[i] = pkt
            gp = s.Gamepad
            axes = {
                "LX": f"{gp.sThumbLX/32767:+.2f}",
                "LY": f"{gp.sThumbLY/32767:+.2f}",
                "RX": f"{gp.sThumbRX/32767:+.2f}",
                "RY": f"{gp.sThumbRY/32767:+.2f}",
                "LT": f"{gp.bLeftTrigger/255:.2f}",
                "RT": f"{gp.bRightTrigger/255:.2f}",
            }
            active = {k: v for k, v in axes.items() if abs(float(v)) > 0.05}
            btns = [str(b) for b in range(16) if gp.wButtons & (1 << b)]
            print(f"XInput {i+1} | {active or '—'} | btns: {btns or '—'}")

    for i in winmm_found:
        info = JOYINFOEX()
        info.dwSize = ctypes.sizeof(info)
        info.dwFlags = JOY_RETURNALL
        if winmm.joyGetPosEx(i, ctypes.byref(info)) != 0:
            print(f"Ctrl WinMM {i} desconectado!")
            winmm_found.remove(i)
            continue
        active = {}
        for name, val, mn, mx in [
            ("X", info.dwXpos, 0, 65535),
            ("Y", info.dwYpos, 0, 65535),
            ("Z", info.dwZpos, 0, 65535),
        ]:
            norm = (val - mn) / (mx - mn) * 2 - 1
            if abs(norm) > 0.05:
                active[name] = f"{norm:+.2f}"
        btns = [str(b) for b in range(32) if info.dwButtons & (1 << b)]
        if active or btns:
            print(f"WinMM  {i} | {active or '—'} | btns: {btns or '—'}")

    time.sleep(0.05)

print("\nTeste concluído.")
