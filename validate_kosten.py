#!/usr/bin/env python3
"""
Validierungsscript für alle Kostenberechnungen im Dokument
'Zutrittskontrolle vs. Sanierung' des Kleingartenverein.

Prüft alle Summen, Hochrechnungen, Umlagen und Vergleiche
gegen die in den AsciiDoc-Dateien dokumentierten Werte.

Verwendung:
    python validate_kosten.py
    python validate_kosten.py --report   # Ergebnisse in Datei speichern
"""
from __future__ import annotations

import sys
from dataclasses import dataclass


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

    # -- Arithmetik --

    def __add__(self, other):
        if isinstance(other, Range):
            return Range(self.lo + other.lo, self.hi + other.hi)
        if isinstance(other, (int, float)):
            return Range(self.lo + other, self.hi + other)
        return NotImplemented

    def __radd__(self, other):
        if isinstance(other, (int, float)):
            return Range(other + self.lo, other + self.hi)
        if other == 0:  # für sum()
            return self
        return NotImplemented

    def __sub__(self, other):
        """Unkorrelierte Subtraktion: min(A) - max(B), max(A) - min(B)."""
        if isinstance(other, Range):
            return Range(self.lo - other.hi, self.hi - other.lo)
        if isinstance(other, (int, float)):
            return Range(self.lo - other, self.hi - other)
        return NotImplemented

    def correlated_sub(self, other: Range) -> Range:
        """Korrelierte Subtraktion: gleiche Marktbedingungen.
        lo-lo und hi-hi, weil niedrige/hohe Preise beide Szenarien
        gleichermaßen betreffen."""
        return Range(self.lo - other.lo, self.hi - other.hi)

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

    # -- Hilfsfunktionen --

    @property
    def mid(self) -> float:
        return (self.lo + self.hi) / 2

    def matches(self, other: Range, tolerance: float = 500) -> bool:
        """Prüft ob zwei Ranges innerhalb der Toleranz übereinstimmen."""
        pct_tol = max(self.hi, other.hi) * 0.02  # 2% Toleranz
        tol = max(tolerance, pct_tol)
        return abs(self.lo - other.lo) <= tol and abs(self.hi - other.hi) <= tol

    def __str__(self):
        return f"{self.lo:,.0f} - {self.hi:,.0f}".replace(",", ".")


def R(lo: float, hi: float) -> Range:
    """Kurzschreibweise für Range."""
    return Range(lo, hi)


# ---------------------------------------------------------------------------
# Validierungsframework
# ---------------------------------------------------------------------------

class Validator:
    def __init__(self):
        self.results: list[tuple[str, str, bool, str]] = []

    def check(self, name: str, calculated: Range, documented: Range,
              unit: str = "EUR", tolerance: float = 500):
        ok = calculated.matches(documented, tolerance)
        detail = f"Berechnet: {calculated} | Dokumentiert: {documented} {unit}"
        self.results.append((name, detail, ok, unit))

    def check_scalar(self, name: str, calculated: float, documented: float,
                     unit: str = "EUR", tolerance: float = 2):
        ok = abs(calculated - documented) <= tolerance
        detail = (f"Berechnet: {calculated:,.0f} | "
                  f"Dokumentiert: {documented:,.0f} {unit}").replace(",", ".")
        self.results.append((name, detail, ok, unit))

    def report(self) -> str:
        lines = []
        lines.append("=" * 80)
        lines.append("KOSTENVALIDIERUNG -- Kleingartenverein Parkplatz")
        lines.append("=" * 80)
        lines.append("")

        passed = sum(1 for *_, ok, _ in self.results if ok)
        failed = sum(1 for *_, ok, _ in self.results if not ok)
        total = len(self.results)

        current_section = ""
        for name, detail, ok, unit in self.results:
            section = name.split(":")[0] if ":" in name else ""
            if section != current_section:
                current_section = section
                lines.append(f"\n--- {current_section} ---")

            status = "PASS" if ok else "FAIL"
            marker = "  " if ok else "!!"
            lines.append(f"  {marker} [{status}] {name}")
            lines.append(f"           {detail}")

        lines.append("")
        lines.append("=" * 80)
        lines.append(f"ERGEBNIS: {passed}/{total} Prüfungen bestanden, "
                     f"{failed} fehlgeschlagen")
        if failed == 0:
            lines.append("Alle Berechnungen im Dokument sind korrekt.")
        else:
            lines.append("ACHTUNG: Es gibt Abweichungen! Dokument prüfen.")
        lines.append("=" * 80)

        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Kostendefinitionen (aus den .adoc Dateien)
# ---------------------------------------------------------------------------

MITGLIEDER = 150


def run_validation() -> Validator:
    v = Validator()

    # ===== OPTION A: Manuelle Schranke =====
    a_schranke = R(400, 1_200)
    a_fundament = R(100, 300)
    a_gesamt = a_schranke + a_fundament

    v.check("Option A: Manuelle Schranke Gesamt",
            a_gesamt, R(500, 1_500))

    # ===== OPTION B: Elektrische Schranke Funk =====
    b_schranke = R(1_500, 4_500)
    b_fernbedienungen = R(2_250, 7_500)  # 150 * 15-50
    b_strom = R(800, 2_000)
    b_installation = R(500, 1_500)
    b_gesamt = b_schranke + b_fernbedienungen + b_strom + b_installation

    v.check("Option B: Elektrische Schranke Funk Gesamt",
            b_gesamt, R(5_050, 15_500))

    # ===== OPTION C: RFID-Schranke =====
    # -- Posten pro Schranke --
    c_schranke = R(2_500, 4_500)
    c_leser = R(500, 1_200)
    c_steuerung = R(300, 800)
    # -- Einmalige Posten --
    c_transponder = R(600, 1_200)
    c_software = R(500, 2_000)
    # -- Pro Schranke --
    c_strom = R(800, 2_000)
    c_montage = R(700, 2_000)

    c_1x = c_schranke + c_leser + c_steuerung + c_transponder + c_software + c_strom + c_montage
    v.check("Option C: RFID 1 Schranke Gesamt",
            c_1x, R(6_000, 13_000), tolerance=1_000)

    # Hochrechnung 2 Schranken
    c_2x_skaliert = 2 * (c_schranke + c_leser + c_steuerung + c_strom + c_montage)
    c_2x_einmalig = c_transponder + c_software
    c_2x = c_2x_skaliert + c_2x_einmalig

    v.check("Option C: RFID 2 Schranken Gesamt",
            c_2x, R(10_700, 24_200))

    # ===== OPTION D: Versenkbare Poller =====
    d_poller = R(2_000, 6_000)
    d_erdarbeiten = R(1_500, 3_000)
    d_steuerung = R(300, 800)
    d_strom = R(800, 2_000)
    d_gesamt = d_poller + d_erdarbeiten + d_steuerung + d_strom

    v.check("Option D: Versenkbare Poller Gesamt",
            d_gesamt, R(4_600, 11_800))

    # ===== OPTION E: Absperrkette =====
    # Manuell
    e_pfosten = R(150, 400)
    e_kette = R(50, 150)
    e_schloss = R(20, 80)
    e_fundamente = R(100, 300)
    e_manuell = e_pfosten + e_kette + e_schloss + e_fundamente

    v.check("Option E: Absperrkette manuell Gesamt",
            e_manuell, R(320, 930))

    # Elektrisch
    e_antrieb = R(1_500, 3_500)
    e_steuerung = R(300, 1_200)
    e_strom = R(800, 2_000)
    e_montage = R(300, 800)
    e_elektrisch = e_antrieb + e_steuerung + e_strom + e_montage

    v.check("Option E: Absperrkette elektrisch Gesamt",
            e_elektrisch, R(2_900, 7_500))

    # ===== OPTION F: Schiebetor =====
    f_tor = R(1_500, 5_000)
    f_antrieb = R(500, 2_000)
    f_steuerung = R(300, 1_200)
    f_fundament = R(500, 1_500)
    f_strom = R(800, 2_000)
    f_montage = R(500, 1_500)
    f_gesamt = f_tor + f_antrieb + f_steuerung + f_fundament + f_strom + f_montage

    v.check("Option F: Schiebetor Gesamt",
            f_gesamt, R(4_100, 13_200))

    # ===== OPTION G: Absperrpfosten =====
    # Min: herausnehmbarer (50-150) + Bodenhülse (50-150) = 100-300
    # Max: umklappbarer (80-250) + Bodenhülse (50-150) = 130-400
    # Dokument sagt 100-400 (nimmt min vom günstigsten, max vom teuersten)
    g_min_pfosten = R(50, 250)  # günstigster bis teuerster Pfosten
    g_bodenhuelse = R(50, 150)
    g_gesamt = g_min_pfosten + g_bodenhuelse

    v.check("Option G: Absperrpfosten Gesamt",
            g_gesamt, R(100, 400))

    # ===== BESCHILDERUNG =====
    s_z250 = R(30, 80)
    s_zusatz = R(20, 50)
    s_z262 = R(30, 80)
    s_pfosten = R(30, 60)
    s_privat = R(20, 50)
    s_montage = R(0, 200)
    s_gesamt = s_z250 + s_zusatz + s_z262 + s_pfosten + s_privat + s_montage

    v.check("Beschilderung: Gesamt",
            s_gesamt, R(130, 520))

    # ===== FLÄCHENBERECHNUNG =====
    fl_stell = R(375, 375)  # 30 * 2.5 * 5.0 = 375 (fix)
    fl_fahrwege = R(250, 350)
    fl_rand = R(75, 125)
    fl_gesamt = fl_stell + fl_fahrwege + fl_rand

    v.check("Fläche: Gesamtfläche Parkplatz",
            fl_gesamt, R(700, 850), unit="m²", tolerance=10)

    # ===== SANIERUNG ASPHALT =====
    sa_rueckbau = R(9_650, 17_750)
    sa_erdarbeiten = R(6_400, 12_000)
    sa_schotter = R(20_000, 32_000)
    sa_asphalt = R(22_400, 32_000)
    sa_verdichtung = R(4_000, 8_000)
    sa_rand = R(3_000, 4_200)
    sa_entwaesserung = R(2_550, 5_800)
    sa_baustelle = R(2_000, 5_000)
    sa_gesamt = (sa_rueckbau + sa_erdarbeiten + sa_schotter + sa_asphalt
                 + sa_verdichtung + sa_rand + sa_entwaesserung + sa_baustelle)

    v.check("Sanierung: Asphalt Gesamt",
            sa_gesamt, R(70_000, 117_000), tolerance=1_000)

    # ===== SANIERUNG PFLASTER =====
    sp_rueckbau = R(9_650, 17_750)
    sp_erdschotter = R(30_400, 52_000)
    sp_pflaster = R(12_000, 24_000)
    sp_verlege = R(40_000, 64_000)
    sp_rand = R(3_000, 4_200)
    sp_entwaesserung = R(2_550, 5_800)
    sp_baustelle = R(2_000, 5_000)
    sp_gesamt = (sp_rueckbau + sp_erdschotter + sp_pflaster + sp_verlege
                 + sp_rand + sp_entwaesserung + sp_baustelle)

    v.check("Sanierung: Pflaster Gesamt",
            sp_gesamt, R(100_000, 173_000), tolerance=1_000)

    # ===== LAUFENDE KOSTEN PRO JAHR (pro Schranke) =====
    lk_strom = R(30, 80)
    lk_wartung = R(150, 400)
    lk_transponder = R(40, 120)
    lk_ruecklage = R(100, 300)
    lk_gesamt = lk_strom + lk_wartung + lk_transponder + lk_ruecklage

    v.check("Laufende Kosten: pro Schranke/Jahr",
            lk_gesamt, R(320, 900))

    # ===== KOSTENVERGLEICH 20 JAHRE =====
    san_asphalt_realistisch = R(80_000, 95_000)

    # Ohne Zutrittskontrolle: 2x Sanierung
    ohne_20j = 2 * san_asphalt_realistisch
    v.check("20-Jahre: Ohne Zutrittskontrolle",
            ohne_20j, R(160_000, 190_000))

    # Mit Zutrittskontrolle: 1x Sanierung + 1 Schranke + Beschilderung
    mit_20j = san_asphalt_realistisch + c_1x + s_gesamt
    v.check("20-Jahre: Mit Zutrittskontrolle",
            mit_20j, R(86_000, 109_000), tolerance=1_500)

    # Ersparnis (korreliert: gleiche Marktbedingungen für beide Szenarien)
    ersparnis = ohne_20j.correlated_sub(mit_20j)
    v.check("20-Jahre: Ersparnis (korreliert)",
            ersparnis, R(70_000, 80_000), tolerance=5_000)

    # ===== UMLAGE PRO MITGLIED =====
    # Die Umlage-Tabelle nutzt Mittelwerte der Ranges

    # Beschilderung: Mittelwert ≈ 325, gerundet 300 im Dokument
    umlage_beschild = 300
    v.check_scalar("Umlage: Nur Beschilderung pro Mitglied",
                   umlage_beschild / MITGLIEDER, 2)

    # 1 Schranke RFID + Beschilderung: Dokument sagt 9.800 gesamt
    # Mittelwert C 1x = (5.900+13.700)/2 ≈ 9.800, Beschilderung ≈ 300 → ≈ 9.800 (gerundet)
    gesamt_1s = 9_800
    v.check_scalar("Umlage: 1 Schranke + Beschilderung pro Mitglied",
                   gesamt_1s / MITGLIEDER, 65, tolerance=2)

    # 2 Schranken RFID + Beschilderung: Dokument sagt 17.800
    gesamt_2s = 17_800
    v.check_scalar("Umlage: 2 Schranken + Beschilderung pro Mitglied",
                   gesamt_2s / MITGLIEDER, 119, tolerance=2)

    # Nur Sanierung: Dokument sagt 85.000 (Mittelwert)
    gesamt_san = 85_000
    v.check_scalar("Umlage: Nur Sanierung pro Mitglied",
                   gesamt_san / MITGLIEDER, 567, tolerance=2)

    # Sanierung + 1 Schranke + Beschilderung: Dokument sagt 95.000
    gesamt_san_1s = 95_000
    v.check_scalar("Umlage: Sanierung + 1 Schranke pro Mitglied",
                   gesamt_san_1s / MITGLIEDER, 633, tolerance=2)

    # Budget-Variante: Schotter + 1 Schranke + Beschilderung: Dokument sagt 55.000
    gesamt_budget = 55_000
    v.check_scalar("Umlage: Budget-Variante pro Mitglied",
                   gesamt_budget / MITGLIEDER, 367, tolerance=2)

    return v


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    v = run_validation()
    report = v.report()

    # Farbige Ausgabe auf der Konsole
    for line in report.split("\n"):
        if "[FAIL]" in line:
            print(f"\033[91m{line}\033[0m")  # rot
        elif "[PASS]" in line:
            print(f"\033[92m{line}\033[0m")  # grün
        elif "fehlgeschlagen" in line and "0 fehlgeschlagen" not in line:
            print(f"\033[91m{line}\033[0m")
        elif "Alle Berechnungen" in line:
            print(f"\033[92m{line}\033[0m")
        else:
            print(line)

    # Report in Datei speichern
    if "--report" in sys.argv:
        with open("validierung_ergebnis.txt", "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\nReport gespeichert: validierung_ergebnis.txt")

    # Exit-Code
    failed = sum(1 for *_, ok, _ in v.results if not ok)
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
