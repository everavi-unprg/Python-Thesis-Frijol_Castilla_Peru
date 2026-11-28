import pandas as pd
import plotly.express as px
import os

#1- Link del proyecto
ubicacion_codigo = os.path.dirname(os.path.abspath(__file__))
link_carpeta = os.path.join(ubicacion_codigo, "..", "Data", "Exportaciones por año-Azatrade", "Resultados_Consolidados")
excel = "Frijol Castilla 2012-2024.xlsx"
link_archivo = os.path.join(link_carpeta, excel)

carpeta_graficos = os.path.join(link_carpeta, "Graficos Generados")
if not os.path.exists(carpeta_graficos):
    os.makedirs(carpeta_graficos)

print("Creando Treemap...")

try:
    #2-
    try:
        df = pd.read_excel(link_archivo, sheet_name='Sheet1')
    except:
        df = pd.read_excel(link_archivo)

    df = df[df['FOBUSD'] >= 1]

    reemplazos = {
        'Corea del Sur (República de Corea)': 'Corea del Sur',
        'Emiratos Árabes Unidos': 'E.A.U.', 
        'Países Bajos (Holanda)': 'Países Bajos'
    }
    df['PAIS_DESCRIPCION'] = df['PAIS_DESCRIPCION'].replace(reemplazos)
    
    #3- Hacer Top 15 Países -> Top 3 Departamentos
    top_15_paises = df.groupby('PAIS_DESCRIPCION')['FOBUSD'].sum().nlargest(15).index.tolist()
    filas_procesadas = []

    #3.1- 15 países principales
    df_top15 = df[df['PAIS_DESCRIPCION'].isin(top_15_paises)]
    for pais, grupo_pais in df_top15.groupby('PAIS_DESCRIPCION'):
        deptos_agrupados = grupo_pais.groupby('DEPARTAMENTO_DESCRIPCION')['FOBUSD'].sum().sort_values(ascending=False)
        top_3_deptos = deptos_agrupados.head(3).index.tolist()
        
        for depto, fob in deptos_agrupados.items():
            if depto in top_3_deptos:
                filas_procesadas.append({'Pais': pais, 'Departamento': depto, 'FOBUSD': fob})
            else:
                filas_procesadas.append({'Pais': pais, 'Departamento': 'Otros Deptos.', 'FOBUSD': fob})

    #3.2- Realizar sección "Otros Países"
    df_otros = df[~df['PAIS_DESCRIPCION'].isin(top_15_paises)]
    if not df_otros.empty:
        deptos_agrupados_otros = df_otros.groupby('DEPARTAMENTO_DESCRIPCION')['FOBUSD'].sum().sort_values(ascending=False)
        top_3_deptos_otros = deptos_agrupados_otros.head(3).index.tolist()
        
        for depto, fob in deptos_agrupados_otros.items():
            if depto in top_3_deptos_otros:
                filas_procesadas.append({'Pais': 'Otros Países', 'Departamento': depto, 'FOBUSD': fob})
            else:
                filas_procesadas.append({'Pais': 'Otros Países', 'Departamento': 'Otros Deptos.', 'FOBUSD': fob})

    df_plot = pd.DataFrame(filas_procesadas)
    df_plot = df_plot.groupby(['Pais', 'Departamento'])['FOBUSD'].sum().reset_index()

    #3.3- Letras y colores
    
    total_global = df_plot['FOBUSD'].sum()
    pais_sums = df_plot.groupby('Pais')['FOBUSD'].sum()

    # Los países en mayúscula y negrita
    df_plot['Pais'] = df_plot.apply(
        lambda row: f"<b>{row['Pais'].upper()} ({(pais_sums[row['Pais']] / total_global)*100:.1f}%)</b>", axis=1
    )

    # Para departamentos soloo 1ra letra mayúscula y sin negrita
    df_plot['Departamento'] = df_plot.apply(
        lambda row: f"{row['Departamento'].capitalize()}<br>({(row['FOBUSD'] / total_global)*100:.1f}%)" if pd.notnull(row['Departamento']) else None, axis=1
    )

    colores_base = [
        '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', 
        '#8c564b', '#e377c2', '#17becf', '#bcbd22', '#aec7e8', 
        '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5', '#c49c94'
    ]
    
    paises_ordenados = pais_sums.sort_values(ascending=False).index.tolist()
    if 'Otros Países' in paises_ordenados:
        paises_ordenados.remove('Otros Países')
        paises_ordenados.append('Otros Países')

    mapa_colores = {'(?)': '#e0e0e0'}
    color_idx = 0
    
    for pais_original in paises_ordenados:
        nombre_con_formato = f"<b>{pais_original.upper()} ({(pais_sums[pais_original] / total_global)*100:.1f}%)</b>"
        if pais_original == 'Otros Países':
            mapa_colores[nombre_con_formato] = '#e0e0e0' 
        else:
            mapa_colores[nombre_con_formato] = colores_base[color_idx % len(colores_base)]
            color_idx += 1

    #4- Anidar el treemap
    fig = px.treemap(
        df_plot,
        path=['Pais', 'Departamento'],
        values='FOBUSD',
        color='Pais', 
        color_discrete_map=mapa_colores 
    )

    #5- Para las etiquetas
    fig.update_traces(
        texttemplate="%{label}", 
        textfont=dict(family="Times New Roman", size=16, color="black"),
        marker=dict(
            line=dict(width=1.8, color='white'), 
            depthfade=True 
        ),
        tiling=dict(pad=3)
    )

    #6- Ya no, esto era para título
    fig.update_layout(
#        title=dict(
#            text="<b>Participación de Mercados Destino y Regiones de Origen (2012-2024)</b>",
#            font=dict(family="Times New Roman", size=18, color="black"),
#            x=0.5, y=0.95 
#        ),
        font=dict(family="Times New Roman"),
        margin=dict(t=10, l=10, r=10, b=10)
    )

    #7- Gráficos en svg
    ruta_guardado = os.path.join(carpeta_graficos, "Objetivo2_Treemap_Anidado_Regiones_Compara2.svg")
    fig.update_layout(paper_bgcolor='white', plot_bgcolor='white')
    fig.write_image(ruta_guardado, format="svg", width=950, height=650)
    
#    #Se decide cambiar a png porque al convertir a pdf solo este svg no cargó
#    ruta_guardado = os.path.join(carpeta_graficos, "Objetivo2_Treemap_Anidado_Regiones_Compara2.png")
#    fig.write_image(ruta_guardado, format="png", width=950, height=650, scale=8)

    print(f"¡LISTO! Gráfico guardado en: {ruta_guardado}")

except Exception as e:
    print(f"ERROR: {e}")