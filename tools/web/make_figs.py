#!/usr/bin/env python3
"""Draws the web flasher's figures, one per language: docs/img/<fig>-<lang>.svg

  devmgr   Windows Device Manager with the NanoVNA under Ports (COM & LPT)
  picker   the browser's serial port picker
  jog      entering the bootloader with the jog at power-on

Run from anywhere: python3 tools/web/make_figs.py
"""
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "img")
FONT = "font-family=\"'Segoe UI',system-ui,-apple-system,Roboto,sans-serif\""

T = {
    "pt": dict(
        dm_title="Gerenciador de Dispositivos", dm_menu=["Arquivo", "Ação", "Exibir", "Ajuda"],
        dm_items=["Adaptadores de rede", "Bluetooth", "Controladores USB (barramento serial universal)",
                  "Portas (COM e LPT)", "Dispositivo Serial USB (COM4)", "Teclados", "Unidades de disco"],
        dm_call=["Este é o NanoVNA", "o número pode ser outro:", "COM3, COM5, COM7…"],
        dm_ids="Propriedades › Detalhes › IDs de hardware",
        dm_open="Win + X  ›  Gerenciador de Dispositivos",
        pk_title="miertink.github.io quer se conectar a uma porta serial",
        pk_item="Dispositivo Serial USB (COM4)", pk_ok="Conectar", pk_cancel="Cancelar",
        pk_hint="escolha a mesma COM que o Gerenciador mostrou",
        jg_steps=["Desligue o aparelho", "Empurre o jog para o ▲ e,", "Solte o jog: está no"],
        jg_steps2=["(USB pode ficar ligado)", "sem soltar, ligue", "modo download"],
        jg_off="desligado", jg_on="ligar", jg_white="tela branca ou parada",
    ),
    "es": dict(
        dm_title="Administrador de dispositivos", dm_menu=["Archivo", "Acción", "Ver", "Ayuda"],
        dm_items=["Adaptadores de red", "Bluetooth", "Controladoras de bus serie universal",
                  "Puertos (COM y LPT)", "Dispositivo serie USB (COM4)", "Teclados", "Unidades de disco"],
        dm_call=["Este es el NanoVNA", "el número puede ser otro:", "COM3, COM5, COM7…"],
        dm_ids="Propiedades › Detalles › Id. de hardware",
        dm_open="Win + X  ›  Administrador de dispositivos",
        pk_title="miertink.github.io quiere conectarse a un puerto serie",
        pk_item="Dispositivo serie USB (COM4)", pk_ok="Conectar", pk_cancel="Cancelar",
        pk_hint="elige el mismo COM que mostró el Administrador",
        jg_steps=["Apaga el equipo", "Empuja el jog hacia ▲ y,", "Suelta el jog: está en"],
        jg_steps2=["(el USB puede seguir conectado)", "sin soltarlo, enciende", "modo descarga"],
        jg_off="apagado", jg_on="encender", jg_white="pantalla blanca o congelada",
    ),
    "en": dict(
        dm_title="Device Manager", dm_menu=["File", "Action", "View", "Help"],
        dm_items=["Network adapters", "Bluetooth", "Universal Serial Bus controllers",
                  "Ports (COM & LPT)", "USB Serial Device (COM4)", "Keyboards", "Disk drives"],
        dm_call=["This is the NanoVNA", "the number may differ:", "COM3, COM5, COM7…"],
        dm_ids="Properties › Details › Hardware Ids",
        dm_open="Win + X  ›  Device Manager",
        pk_title="miertink.github.io wants to connect to a serial port",
        pk_item="USB Serial Device (COM4)", pk_ok="Connect", pk_cancel="Cancel",
        pk_hint="pick the same COM that Device Manager showed",
        jg_steps=["Switch the unit off", "Push the jog towards ▲ and,", "Let go of the jog: it is in"],
        jg_steps2=["(USB may stay plugged in)", "still holding it, switch on", "download mode"],
        jg_off="off", jg_on="switch on", jg_white="white or frozen screen",
    ),
}

ACC = "#3d6bff"     # accent (DipStick blue)
HI = "#ffcd00"      # callout yellow


def t(x, y, s, size=15, fill="#1b1b1b", weight=400, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" {FONT}>'
            + "".join(body) + "</svg>\n")


def devmgr(L):
    b = [f'<rect width="760" height="440" fill="#0d0e12"/>']
    # window
    b.append('<rect x="20" y="44" width="470" height="376" rx="8" fill="#fff" stroke="#9aa0ad"/>')
    b.append('<path d="M20 52a8 8 0 0 1 8-8h454a8 8 0 0 1 8 8v26H20z" fill="#eef0f4"/>')
    b.append(t(36, 66, L["dm_title"], 14))
    for i, g in enumerate(["–", "□", "✕"]):
        b.append(t(420 + i * 24, 66, g, 14, "#555", anchor="middle"))
    x = 36
    for m in L["dm_menu"]:
        b.append(t(x, 98, m, 13, "#333"))
        x += len(m) * 7.5 + 18
    b.append('<line x1="20" y1="110" x2="490" y2="110" stroke="#d5d8de"/>')
    # tree
    y = 138
    b.append('<rect x="36" y="126" width="14" height="11" rx="2" fill="#5b6475"/>')
    b.append(t(58, y, "DESKTOP", 14))
    rows = L["dm_items"]
    y += 30
    for i, s in enumerate(rows):
        if i == 4:      # the port, one level in
            b.append(f'<rect x="64" y="{y - 18}" width="300" height="26" rx="3" fill="#cce4ff" stroke="{ACC}"/>')
            b.append(f'<path d="M78 {y - 11}h14v10h-14z" fill="none" stroke="#555" stroke-width="1.5"/>')
            b.append(f'<path d="M81 {y - 1}v4M89 {y - 1}v4" stroke="#555" stroke-width="1.5"/>')
            b.append(t(100, y, s, 14, "#000", 600))
        else:
            open_ = i == 3
            b.append(t(42, y, "⌄" if open_ else "›", 15, "#444", anchor="middle"))
            b.append(f'<rect x="54" y="{y - 12}" width="14" height="11" rx="2" fill="{"#c9a227" if open_ else "#8a93a6"}"/>')
            b.append(t(76, y, s, 14, "#1b1b1b", 600 if open_ else 400))
        y += 32
    # callout
    b.append(f'<path d="M372 {138 + 30 + 4 * 32 - 5} L520 {200}" stroke="{HI}" stroke-width="3" fill="none"/>')
    b.append(f'<circle cx="372" cy="{138 + 30 + 4 * 32 - 5}" r="5" fill="{HI}"/>')
    b.append(f'<rect x="510" y="150" width="232" height="92" rx="10" fill="{HI}"/>')
    b.append(t(626, 180, L["dm_call"][0], 18, "#111", 700, "middle"))
    b.append(t(626, 206, L["dm_call"][1], 14, "#111", anchor="middle"))
    b.append(t(626, 226, L["dm_call"][2], 14, "#111", anchor="middle"))
    # hardware ids
    b.append('<rect x="510" y="270" width="232" height="96" rx="10" fill="#171920" stroke="#2b2f3b"/>')
    b.append(t(526, 296, L["dm_ids"], 12, "#9497a6"))
    b.append('<rect x="526" y="310" width="200" height="38" rx="5" fill="#fff"/>')
    b.append(t(626, 335, "USB\\VID_04B4&PID_0008", 14, "#000", 700, "middle",
               'font-family="Consolas,Menlo,monospace"'))
    # how to open
    b.append(t(20, 28, L["dm_open"], 16, "#ececf1", 600))
    return svg(760, 440, b)


def picker(L):
    b = ['<rect width="760" height="300" fill="#0d0e12"/>']
    b.append('<rect x="120" y="20" width="520" height="240" rx="12" fill="#fff" stroke="#9aa0ad"/>')
    b.append(t(144, 56, L["pk_title"], 15, "#1b1b1b", 600))
    b.append('<rect x="144" y="76" width="472" height="110" rx="6" fill="#fff" stroke="#d5d8de"/>')
    b.append(f'<rect x="146" y="80" width="468" height="34" rx="4" fill="#cce4ff"/>')
    b.append(t(160, 102, L["pk_item"], 14, "#000", 600))
    b.append(f'<rect x="438" y="218" width="84" height="30" rx="15" fill="{ACC}"/>')
    b.append(t(480, 238, L["pk_ok"], 14, "#fff", 600, "middle"))
    b.append('<rect x="530" y="218" width="88" height="30" rx="15" fill="#fff" stroke="#9aa0ad"/>')
    b.append(t(574, 238, L["pk_cancel"], 14, ACC, 600, "middle"))
    # markers
    b.append(f'<circle cx="128" cy="97" r="13" fill="{HI}"/>' + t(128, 102, "1", 15, "#111", 700, "middle"))
    b.append(f'<circle cx="430" cy="233" r="13" fill="{HI}"/>' + t(430, 238, "2", 15, "#111", 700, "middle"))
    b.append(t(380, 288, L["pk_hint"], 14, "#9497a6", anchor="middle"))
    return svg(760, 300, b)


def unit(x, y, screen, lever=0, power=None):
    """A V2_2 in portrait, ports on the right. lever: 0 rest, -1 pushed to ▲."""
    b = [f'<g transform="translate({x},{y})">']
    b.append('<rect x="0" y="0" width="150" height="236" rx="10" fill="#22252d" stroke="#5b6475" stroke-width="2"/>')
    scr = {"off": "#0b0c0f", "on": "#dfe8f5", "white": "#ffffff"}[screen]
    b.append(f'<rect x="14" y="16" width="112" height="150" rx="3" fill="{scr}" stroke="#c9a227" stroke-width="1.5"/>')
    if screen == "on":
        for i in range(6):
            b.append(f'<rect x="22" y="{28 + i * 22}" width="{70 if i % 2 else 90}" height="8" rx="2" fill="#8fa3c4"/>')
    b.append(t(70, 200, "NanoVNA V2", 13, "#c9a227", 600, "middle"))
    # SMA connectors
    for cy, name in ((40, "CH1"), (112, "CH0")):
        b.append(f'<rect x="150" y="{cy - 9}" width="22" height="18" rx="2" fill="#c9a227"/>')
        b.append(t(144, cy + 4, name, 9, "#c9a227", 600, "end"))
    # jog marks and lever
    for cy, g in ((148, "▲"), (166, "■"), (184, "▼")):
        b.append(t(140, cy + 4, g, 10, "#c9a227", anchor="middle"))
    ly = 166 + lever * 14
    b.append(f'<rect x="150" y="{ly - 6}" width="16" height="12" rx="3" fill="#9aa0ad" stroke="#ececf1"/>')
    if lever:
        b.append(f'<path d="M186 184 V{ly + 2}" stroke="{HI}" stroke-width="4" fill="none"/>')
        b.append(f'<path d="M178 {ly + 8} L186 {ly - 4} L194 {ly + 8}z" fill="{HI}"/>')
    if power:
        col = "#e4002b" if power == "off" else "#00a651"
        b.append(f'<circle cx="75" cy="262" r="12" fill="none" stroke="{col}" stroke-width="3"/>')
        b.append(f'<path d="M75 246v14" stroke="{col}" stroke-width="3"/>')
    b.append("</g>")
    return "".join(b)


def jog(L):
    b = ['<rect width="760" height="430" fill="#0d0e12"/>']
    xs = (36, 290, 544)
    states = (("off", 0, "off", L["jg_off"]), ("off", -1, "on", L["jg_on"]), ("white", 0, None, L["jg_white"]))
    for i, (x, (scr, lev, pwr, cap)) in enumerate(zip(xs, states)):
        b.append(f'<circle cx="{x + 12}" cy="32" r="15" fill="{HI}"/>' + t(x + 12, 38, str(i + 1), 17, "#111", 700, "middle"))
        b.append(t(x + 36, 30, L["jg_steps"][i], 14, "#ececf1", 600))
        b.append(t(x + 36, 48, L["jg_steps2"][i], 13, "#ececf1" if i else "#9497a6", 600 if i else 400))
        b.append(unit(x + 10, 74, scr, lev, pwr))
        b.append(t(x + 85, 368 if pwr else 340, cap, 13, "#9497a6", anchor="middle"))
    for x in (238, 492):
        b.append(f'<path d="M{x} 190 h26 M{x + 18} 182 l8 8 -8 8" stroke="#5b6475" stroke-width="3" fill="none"/>')
    return svg(760, 430, b)


def main():
    os.makedirs(OUT, exist_ok=True)
    for lang, L in T.items():
        for name, fn in (("devmgr", devmgr), ("picker", picker), ("jog", jog)):
            with open(os.path.join(OUT, f"{name}-{lang}.svg"), "w", encoding="utf-8") as f:
                f.write(fn(L))
    print("written to", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
