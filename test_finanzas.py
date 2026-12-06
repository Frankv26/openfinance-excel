import pytest
import pandas as pd
from finanzas import inversiones, ratios, caja


def test_inversion():
    van,tir,plazo = inversiones([-1000,600,600],0.1)
    assert van == pytest.approx(41.322314)
    assert tir == pytest.approx(0.1306623863)
    assert plazo == pytest.approx(1+400/600)


def test_no_recuperacion():
    assert inversiones([-100,20],0.1)[2] is None


def test_tasa_invalida():
    with pytest.raises(ValueError):
        inversiones([-100,120],-1)


def test_ratios():
    r=ratios(500,250,1000,400,600,800,100)
    assert r['Liquidez corriente']==2
    assert r['Endeudamiento']==0.4
    assert r['Margen neto']==0.125


def test_division_cero():
    assert ratios(500,0,1000,400,600,0,100)['Liquidez corriente'] is None


def test_caja():
    r=caja(pd.DataFrame({'Periodo':['A','B'],'Ingresos':[100,200],'Egresos':[80,150]}),10)
    assert list(r['Saldo acumulado'])==[30,80]


def test_caja_negativa():
    with pytest.raises(ValueError):
        caja(pd.DataFrame({'Periodo':['A'],'Ingresos':[100],'Egresos':[-1]}))
