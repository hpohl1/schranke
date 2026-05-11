#!/usr/bin/env python3
"""
Generiert _variablen.adoc aus kosten.yaml.

Liest alle Einzelposten, berechnet Summen, Hochrechnungen, Umlagen
und 20-Jahres-Vergleich. Schreibt alles als AsciiDoc-Attribute.

Verwendung:
    python generate_variablen.py
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import yaml


# ---------------------------------------------------------------------------
# Range-Klasse
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Range:
    """Preisspanne mit min/max-Wert. Unterstützt Arithmetik."""

    lo: float
    hi: float

    def __post_init__(self):
        if self.lo > self.hi:
            raise ValueError(f"lo ({self.lo}) darf nicht größer als hi ({self.hi}) sein")

    def __add__(self, other):
        if isinstance(other, Range):
            return Range(self.lo + other.lo, self.hi + other.hi)
        if isinstance(other, (int, float)):
            return Range(self.lo + other, self.hi + other)
        return NotImplemented

    def __radd__(self, other):
        if other == 0:
            return self
        if isinstance(other, (int, float)):
            return Range(other + self.lo, other + self.hi)
        return NotImplemented

    def __sub__(self, other):
        """Unkorrelierte Subtraktion: min(A) - max(B), max(A) - min(B)."""
        if isinstance(other, Range):
            return Range(self.lo - other.hi, self.hi - other.lo)
        if isinstance(other, (int, float)):
            return Range(self.lo - other, self.hi - other)
        return NotImplemented

    def __mul__(self, other):
        if isinstance(other, (int, float)):
            return Range(self.lo * other, self.hi * other)
        return NotImplemented

    def __rmul__(self, other):
        return self.__mul__(other)

    def __truediv__(self, other):
        if isinstance(other, (int, float)):
            return Range(self.lo / other, self.hi / other)
        return NotImplemented

    @property
    def mid(self) -> float:
        return (self.lo + self.hi) / 2

    def correlated_sub(self, other: Range) -> Range:
        """Korrelierte Subtraktion: lo-lo, hi-hi.
        Sinnvoll wenn gleiche Marktbedingungen beide Szenarien betreffen."""
        return Range(self.lo - other.lo, self.hi - other.hi)


def R(pair) -> Range:
    """Erzeugt Range aus [min, max] Liste (wie im YAML)."""
    return Range(pair[0], pair[1])


# ---------------------------------------------------------------------------
# Formatierung
# ---------------------------------------------------------------------------

def fmt(val: float) -> str:
    """Formatiert Zahl mit Tausenderpunkt: 12345 → '12.345'."""
    if val == int(val):
        return f"{int(val):,}".replace(",", ".")
    return f"{val:,.0f}".replace(",", ".")


# ---------------------------------------------------------------------------
# Daten laden und berechnen
# ---------------------------------------------------------------------------

def load_and_calculate(yaml_path: Path) -> dict[str, str]:
    """Lädt YAML, berechnet alles, gibt dict mit attributname→wert zurück."""
    with open(yaml_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)

    attrs: dict[str, str] = {}
    mitglieder = data["mitglieder"]
    einfahrten = data.get("einfahrten", 1)
    attrs["mitglieder"] = str(mitglieder)
    attrs["einfahrten"] = str(einfahrten)

    def add(prefix: str, r: Range):
        attrs[f"{prefix}_lo"] = fmt(r.lo)
        attrs[f"{prefix}_hi"] = fmt(r.hi)
        attrs[f"{prefix}_mid"] = fmt(r.mid)

    def add_scalar(name: str, val: float):
        attrs[name] = fmt(val)

    # ===== OPTION A =====
    a = data["option_a"]
    a_schranke = R(a["schranke"])
    a_fundament = R(a["fundament"])
    a_gesamt = a_schranke + a_fundament

    add("a_schranke", a_schranke)
    add("a_fundament", a_fundament)
    add("a_gesamt", a_gesamt)

    # ===== OPTION B =====
    b = data["option_b"]
    b_schranke = R(b["schranke_antrieb"])
    b_fernbedienungen = R(b["fernbedienungen_150"])
    b_strom = R(b["stromanschluss"])
    b_install = R(b["installation"])
    b_gesamt = b_schranke + b_fernbedienungen + b_strom + b_install

    add("b_schranke", b_schranke)
    add("b_fernbedienungen", b_fernbedienungen)
    add("b_strom", b_strom)
    add("b_install", b_install)
    add("b_gesamt", b_gesamt)

    # ===== OPTION C =====
    c = data["option_c"]
    c_ps = c["pro_schranke"]
    c_em = c["einmalig"]

    c_schranke = R(c_ps["schranke_antrieb"])
    c_leser = R(c_ps["lesegeraet"])
    c_steuerung = R(c_ps["steuerung"])
    c_strom = R(c_ps["stromanschluss"])
    c_montage = R(c_ps["montage"])
    c_transponder = R(c_em["transponder_150"])
    c_software = R(c_em["software"])

    c_pro_schranke = c_schranke + c_leser + c_steuerung + c_strom + c_montage
    c_einmalig = c_transponder + c_software
    c_1x = c_pro_schranke + c_einmalig
    c_2x = 2 * c_pro_schranke + c_einmalig

    add("c_schranke", c_schranke)
    add("c_leser", c_leser)
    add("c_steuerung", c_steuerung)
    add("c_strom", c_strom)
    add("c_montage", c_montage)
    add("c_transponder", c_transponder)
    add("c_software", c_software)
    add("c_1x_gesamt", c_1x)
    add("c_2x_gesamt", c_2x)

    add("c_2x_schranke", 2 * c_schranke)
    add("c_2x_leser", 2 * c_leser)
    add("c_2x_steuerung", 2 * c_steuerung)
    add("c_2x_strom", 2 * c_strom)
    add("c_2x_montage", 2 * c_montage)

    # ===== OPTION D =====
    d = data["option_d"]
    d_poller = R(d["poller_antrieb"])
    d_erd = R(d["erdarbeiten_schacht"])
    d_steuerung = R(d["steuerung"])
    d_strom = R(d["stromanschluss"])
    d_gesamt = d_poller + d_erd + d_steuerung + d_strom

    add("d_poller", d_poller)
    add("d_erd", d_erd)
    add("d_steuerung", d_steuerung)
    add("d_strom", d_strom)
    add("d_gesamt", d_gesamt)

    # ===== OPTION E =====
    em = data["option_e"]["manuell"]
    ee = data["option_e"]["elektrisch"]

    e_pfosten = R(em["sperrpfosten_set"])
    e_zylinder = R(em["profilhalbzylinder"])
    e_kette = R(em["absperrkette"])
    e_reflektor = R(em["reflektoren"])
    e_fundamente = R(em["fundamente_2"])
    e_montage = R(em["montage"])
    e_manuell = e_pfosten + e_zylinder + e_kette + e_reflektor + e_fundamente + e_montage

    add("e_pfosten", e_pfosten)
    add("e_zylinder", e_zylinder)
    add("e_kette", e_kette)
    add("e_reflektor", e_reflektor)
    add("e_fundamente", e_fundamente)
    add("e_montage", e_montage)
    add("e_manuell_gesamt", e_manuell)

    # 3 Einfahrten -- Hardware skaliert linear, Schließanlagen-Setup einmalig
    e_pfosten_3 = einfahrten * e_pfosten
    e_zylinder_3 = einfahrten * e_zylinder
    e_kette_3 = einfahrten * e_kette
    e_reflektor_3 = einfahrten * e_reflektor
    e_fundamente_3 = einfahrten * e_fundamente
    e_montage_3 = einfahrten * e_montage
    e_schliessanlage_setup = Range(0, 150)  # einmalig: Sicherungskartennachweis, Versand, ggf. Setup-Pauschale
    e_3einf = (e_pfosten_3 + e_zylinder_3 + e_kette_3 + e_reflektor_3
               + e_fundamente_3 + e_montage_3 + e_schliessanlage_setup)

    add("e_pfosten_3", e_pfosten_3)
    add("e_zylinder_3", e_zylinder_3)
    add("e_kette_3", e_kette_3)
    add("e_reflektor_3", e_reflektor_3)
    add("e_fundamente_3", e_fundamente_3)
    add("e_montage_3", e_montage_3)
    add("e_schliessanlage_setup", e_schliessanlage_setup)
    add("e_3einf_gesamt", e_3einf)
    add_scalar("e_3einf_pro_mitglied", round(e_3einf.mid / mitglieder))

    e_antrieb = R(ee["kettenantrieb"])
    e_steuerung = R(ee["steuerung_leser"])
    e_estrom = R(ee["stromanschluss"])
    e_emontage = R(ee["montage"])
    e_elektrisch = e_antrieb + e_steuerung + e_estrom + e_emontage

    add("e_antrieb", e_antrieb)
    add("e_steuerung", e_steuerung)
    add("e_estrom", e_estrom)
    add("e_emontage", e_emontage)
    add("e_elektrisch_gesamt", e_elektrisch)

    # ===== OPTION F =====
    f = data["option_f"]
    f_tor = R(f["tor"])
    f_antrieb = R(f["torantrieb"])
    f_steuerung = R(f["steuerung_leser"])
    f_fundament = R(f["fundament_schiene"])
    f_strom = R(f["stromanschluss"])
    f_montage = R(f["montage"])
    f_gesamt = f_tor + f_antrieb + f_steuerung + f_fundament + f_strom + f_montage

    add("f_tor", f_tor)
    add("f_antrieb", f_antrieb)
    add("f_steuerung", f_steuerung)
    add("f_fundament", f_fundament)
    add("f_strom", f_strom)
    add("f_montage", f_montage)
    add("f_gesamt", f_gesamt)

    # ===== OPTION G =====
    g = data["option_g"]
    g_pfosten = R(g["pfosten"])
    g_boden = R(g["bodenhuelse_einbau"])
    g_gesamt = g_pfosten + g_boden

    add("g_pfosten", g_pfosten)
    add("g_boden", g_boden)
    add("g_gesamt", g_gesamt)

    # ===== BESCHILDERUNG =====
    s = data["beschilderung"]
    s_items = [R(v) for v in s.values()]
    s_gesamt = sum(s_items)

    add("s_z250", R(s["zeichen_250"]))
    add("s_zusatz", R(s["zusatzzeichen"]))
    add("s_z262", R(s["zeichen_262"]))
    add("s_pfosten", R(s["schilderpfosten"]))
    add("s_privat", R(s["privatparkplatz"]))
    add("s_montage", R(s["montage"]))
    add("s_gesamt", s_gesamt)

    # ===== FLÄCHE =====
    fl = data["flaeche"]
    fl_stell = R(fl["stellplaetze_30"])
    fl_fahr = R(fl["fahrwege"])
    fl_rand = R(fl["randbereiche"])
    fl_gesamt = fl_stell + fl_fahr + fl_rand

    add("fl_stell", fl_stell)
    add("fl_fahr", fl_fahr)
    add("fl_rand", fl_rand)
    add("fl_gesamt", fl_gesamt)

    # ===== SANIERUNG ASPHALT =====
    sa = data["sanierung_asphalt"]
    sa_items = [R(v) for v in sa.values()]
    sa_gesamt = sum(sa_items)
    sa_realistisch = R(data["sanierung_asphalt_realistisch"])

    sa_keys = ["rueckbau_entsorgung", "erdarbeiten", "schottertragschicht",
               "asphaltdeckschicht", "verdichtung", "randeinfassung_120lfm",
               "entwaesserung_2gullys", "baustelleneinrichtung"]
    for k in sa_keys:
        add(f"sa_{k}", R(sa[k]))
    add("sa_gesamt", sa_gesamt)
    add("sa_realistisch", sa_realistisch)

    # ===== SANIERUNG PFLASTER =====
    sp = data["sanierung_pflaster"]
    sp_items = [R(v) for v in sp.values()]
    sp_gesamt = sum(sp_items)

    sp_keys = ["rueckbau_entsorgung", "erdarbeiten_schotter", "pflasterbett_material",
               "verlegearbeiten", "randeinfassung", "entwaesserung_2gullys",
               "baustelleneinrichtung"]
    for k in sp_keys:
        add(f"sp_{k}", R(sp[k]))
    add("sp_gesamt", sp_gesamt)
    add("sp_realistisch", Range(120_000, 140_000))

    # ===== SANIERUNG SCHOTTER =====
    sc = R(data["sanierung_schotter"])
    add("sc_gesamt", sc)

    # ===== LAUFENDE KOSTEN =====
    lk = data["laufende_kosten"]
    lk_items = [R(v) for v in lk.values()]
    lk_gesamt = sum(lk_items)

    add("lk_strom", R(lk["strom"]))
    add("lk_wartung", R(lk["wartung"]))
    add("lk_transponder", R(lk["ersatztransponder"]))
    add("lk_ruecklage", R(lk["reparaturruecklage"]))
    add("lk_gesamt", lk_gesamt)

    # ===== 20-JAHRES-VERGLEICH =====
    ohne_20j = 2 * sa_realistisch
    mit_20j = sa_realistisch + c_1x + s_gesamt
    ersparnis = ohne_20j.correlated_sub(mit_20j)

    add("v20_ohne", ohne_20j)
    add("v20_mit", mit_20j)
    add("v20_ersparnis", ersparnis)

    # ===== UMLAGE PRO MITGLIED =====
    uml_beschild = round(s_gesamt.mid)
    uml_1s = round(c_1x.mid + s_gesamt.mid)
    uml_2s = round(c_2x.mid + s_gesamt.mid)
    uml_san = round(sa_realistisch.mid)
    uml_san_1s = round(sa_realistisch.mid + c_1x.mid + s_gesamt.mid)
    uml_budget = round(sc.mid + c_1x.mid + s_gesamt.mid)

    add_scalar("uml_beschild_gesamt", uml_beschild)
    add_scalar("uml_beschild_pro", math.floor(uml_beschild / mitglieder))

    add_scalar("uml_1s_gesamt", uml_1s)
    add_scalar("uml_1s_pro", round(uml_1s / mitglieder))

    add_scalar("uml_2s_gesamt", uml_2s)
    add_scalar("uml_2s_pro", round(uml_2s / mitglieder))

    add_scalar("uml_san_gesamt", uml_san)
    add_scalar("uml_san_pro", round(uml_san / mitglieder))

    add_scalar("uml_san_1s_gesamt", uml_san_1s)
    add_scalar("uml_san_1s_pro", round(uml_san_1s / mitglieder))

    add_scalar("uml_budget_gesamt", uml_budget)
    add_scalar("uml_budget_pro", round(uml_budget / mitglieder))

    return attrs


# ---------------------------------------------------------------------------
# AsciiDoc-Ausgabe
# ---------------------------------------------------------------------------

def write_adoc(attrs: dict[str, str], output_path: Path):
    lines = [
        "// ==========================================================================",
        "// GENERIERTE DATEI -- nicht manuell bearbeiten!",
        "// Quelle: kosten.yaml -> generate_variablen.py -> _variablen.adoc",
        "// ==========================================================================",
        "",
    ]

    sections = {
        "a_": "Option A: Manuelle Schranke",
        "b_": "Option B: Elektrische Schranke Funk",
        "c_": "Option C: RFID-Schranke",
        "d_": "Option D: Versenkbare Poller",
        "e_": "Option E: Absperrkette",
        "f_": "Option F: Schiebetor",
        "g_": "Option G: Absperrpfosten",
        "s_": "Beschilderung",
        "fl_": "Flächenberechnung",
        "sa_": "Sanierung Asphalt",
        "sp_": "Sanierung Pflaster",
        "sc_": "Sanierung Schotter",
        "lk_": "Laufende Kosten",
        "v20_": "20-Jahres-Vergleich",
        "uml_": "Umlage pro Mitglied",
        "mitglieder": "Allgemein",
    }

    current_section = ""
    for key, val in attrs.items():
        for prefix, section_name in sections.items():
            if key.startswith(prefix):
                if section_name != current_section:
                    current_section = section_name
                    lines.append(f"// --- {section_name} ---")
                break
        lines.append(f":{key}: {val}")

    lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    base = Path(__file__).parent
    yaml_path = base / "kosten.yaml"
    adoc_path = base / "_variablen.adoc"

    attrs = load_and_calculate(yaml_path)
    write_adoc(attrs, adoc_path)
    print(f"Generiert: {adoc_path.name} ({len(attrs)} Attribute)")


if __name__ == "__main__":
    main()
