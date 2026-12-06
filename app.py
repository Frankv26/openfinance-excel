import io
import pandas as pd
import streamlit as st
from finanzas import inversiones, ratios, caja

st.set_page_config(page_title='OpenFinance Excel', page_icon='📊', layout='wide')
st.title('OpenFinance Excel')
st.caption('v0.1 · Análisis financiero de código abierto · Uso educativo y analítico')
moneda = st.sidebar.selectbox('Moneda de presentación (sin conversión)', ['PEN', 'USD', 'EUR'])
modulo = st.sidebar.radio('Módulos', ['Evaluación de inversiones', 'Análisis financiero', 'Flujo de caja'])

def mostrar(valor, formato):
    return 'No definido' if valor is None else format(valor, formato)

try:
    if modulo == 'Evaluación de inversiones':
        st.header(modulo)
        st.caption('Flujos de igual duración; tasa efectiva por periodo. Recuperación simple con interpolación lineal.')
        tasa = st.number_input('Tasa de descuento por periodo (%)', min_value=-99.0, value=10.0) / 100
        datos = st.text_area('Flujos separados por punto y coma (incluya inversión inicial negativa)', '-1000; 600; 600')
        van, tir, plazo = inversiones([float(x.strip()) for x in datos.split(';')], tasa)
        a,b,c = st.columns(3)
        a.metric('VAN (' + moneda + ')', mostrar(van, ',.2f'))
        b.metric('TIR por periodo', mostrar(tir, '.2%'))
        c.metric('Recuperación (periodos)', mostrar(plazo, '.2f'))
    elif modulo == 'Análisis financiero':
        st.header(modulo)
        st.caption('Introduzca valores de una misma moneda y periodo. ROA y ROE usan saldos finales, no promedios.')
        nombres = ['Activo corriente','Pasivo corriente','Activo total','Pasivo total','Patrimonio','Ventas netas','Utilidad neta']
        valores = [st.number_input(n, value=float(v)) for n,v in zip(nombres,[500,250,1000,400,600,800,100])]
        if not abs(valores[2]-valores[3]-valores[4]) < 0.01:
            st.warning('El balance no cuadra: activo total debe igualar pasivo más patrimonio.')
        for i,(nombre,valor) in enumerate(ratios(*valores).items()):
            st.metric(nombre, mostrar(valor, '.2f' if i == 0 else '.2%'))
    else:
        st.header(modulo)
        st.caption('Los periodos deben estar en orden cronológico. Los egresos se ingresan como números positivos.')
        archivo = st.file_uploader('Importar Excel (.xlsx), primera hoja', type=['xlsx'])
        base = pd.DataFrame({'Periodo':['Enero','Febrero','Marzo'],'Ingresos':[1000,1200,1500],'Egresos':[800,900,1000]})
        if archivo is not None:
            if archivo.size > 5*1024*1024:
                raise ValueError('El archivo supera 5 MB.')
            base = pd.read_excel(archivo, engine='openpyxl')
        datos = st.data_editor(base, num_rows='dynamic')
        saldo = st.number_input('Saldo inicial', value=0.0)
        resultado = caja(datos, saldo)
        st.dataframe(resultado)
        st.line_chart(resultado.set_index('Periodo')['Saldo acumulado'])
        salida = io.BytesIO()
        seguro = resultado.copy()
        seguro['Periodo'] = seguro['Periodo'].map(lambda x: "'"+x if isinstance(x,str) and x.lstrip().startswith(('=','+','-','@')) else x)
        seguro.to_excel(salida, index=False, engine='openpyxl')
        st.download_button('Exportar reporte Excel', salida.getvalue(), 'flujo_caja.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
except (ValueError, TypeError, OverflowError, OSError) as e:
    st.error('No se pudo procesar la información. ' + str(e))
