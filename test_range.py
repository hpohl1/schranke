"""Unit-Tests für die Range-Klasse."""
import pytest
from generate_variablen import Range


class TestRangeConstruction:
    def test_basic(self):
        r = Range(100, 200)
        assert r.lo == 100
        assert r.hi == 200

    def test_equal_bounds(self):
        r = Range(500, 500)
        assert r.lo == r.hi == 500

    def test_lo_greater_hi_raises(self):
        with pytest.raises(ValueError):
            Range(200, 100)


class TestRangeAddition:
    def test_range_plus_range(self):
        r = Range(100, 200) + Range(50, 80)
        assert r == Range(150, 280)

    def test_range_plus_scalar(self):
        r = Range(100, 200) + 50
        assert r == Range(150, 250)

    def test_scalar_plus_range(self):
        r = 50 + Range(100, 200)
        assert r == Range(150, 250)

    def test_sum_builtin(self):
        items = [Range(10, 20), Range(30, 40), Range(50, 60)]
        r = sum(items)
        assert r == Range(90, 120)

    def test_sum_empty_with_start(self):
        r = sum([Range(10, 20)], Range(0, 0))
        assert r == Range(10, 20)


class TestRangeSubtraction:
    def test_uncorrelated(self):
        # A=[100,200] - B=[30,50] → [100-50, 200-30] = [50, 170]
        r = Range(100, 200) - Range(30, 50)
        assert r == Range(50, 170)

    def test_scalar_sub(self):
        r = Range(100, 200) - 30
        assert r == Range(70, 170)

    def test_correlated(self):
        # lo-lo, hi-hi → [100-30, 200-50] = [70, 150]
        r = Range(100, 200).correlated_sub(Range(30, 50))
        assert r == Range(70, 150)


class TestRangeMultiplication:
    def test_range_times_scalar(self):
        r = Range(100, 200) * 3
        assert r == Range(300, 600)

    def test_scalar_times_range(self):
        r = 3 * Range(100, 200)
        assert r == Range(300, 600)

    def test_multiply_by_zero(self):
        r = Range(100, 200) * 0
        assert r == Range(0, 0)


class TestRangeDivision:
    def test_divide_by_scalar(self):
        r = Range(100, 200) / 2
        assert r == Range(50, 100)

    def test_divide_by_float(self):
        r = Range(150, 300) / 1.5
        assert r == Range(100, 200)


class TestRangeMid:
    def test_mid(self):
        assert Range(100, 200).mid == 150

    def test_mid_equal_bounds(self):
        assert Range(500, 500).mid == 500

    def test_mid_odd(self):
        assert Range(0, 1).mid == 0.5


class TestRangeNotImplemented:
    def test_add_string(self):
        assert Range(1, 2).__add__("x") is NotImplemented

    def test_mul_string(self):
        assert Range(1, 2).__mul__("x") is NotImplemented

    def test_div_string(self):
        assert Range(1, 2).__truediv__("x") is NotImplemented

    def test_sub_string(self):
        assert Range(1, 2).__sub__("x") is NotImplemented


class TestRangeRealWorldScenario:
    """Testet eine typische Berechnung wie im Projekt."""

    def test_option_c_hochrechnung(self):
        # Pro Schranke
        schranke = Range(2500, 4500)
        leser = Range(500, 1200)
        steuerung = Range(300, 800)
        strom = Range(800, 2000)
        montage = Range(700, 2000)
        pro_schranke = schranke + leser + steuerung + strom + montage
        assert pro_schranke == Range(4800, 10500)

        # Einmalig
        transponder = Range(600, 1200)
        software = Range(500, 2000)
        einmalig = transponder + software
        assert einmalig == Range(1100, 3200)

        # 1 Schranke
        gesamt_1x = pro_schranke + einmalig
        assert gesamt_1x == Range(5900, 13700)

        # 2 Schranken: pro_schranke verdoppelt, einmalig bleibt
        gesamt_2x = 2 * pro_schranke + einmalig
        assert gesamt_2x == Range(10700, 24200)

    def test_umlage_berechnung(self):
        gesamt = Range(6000, 13000)
        pro_mitglied = gesamt / 150
        assert pro_mitglied.lo == 40
        assert pro_mitglied.hi == pytest.approx(86.666, abs=0.01)

    def test_20_jahres_ersparnis(self):
        sanierung = Range(80000, 95000)
        ohne = 2 * sanierung
        schranke = Range(6000, 13000)
        mit = sanierung + schranke

        # Korreliert: gleiche Marktlage
        ersparnis = ohne.correlated_sub(mit)
        assert ersparnis == Range(74000, 82000)
