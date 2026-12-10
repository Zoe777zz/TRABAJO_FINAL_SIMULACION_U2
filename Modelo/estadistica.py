"""Experimentos, estadísticas por réplica y exportación a CSV/JSON."""
import csv
import json
import math
from pathlib import Path
from functools import lru_cache
from statistics import mean, variance
from configuracion import (REABASTECIMIENTOS, INCREMENTO_OBJETIVO, DIAS,
    REPETICIONES, DEMANDA_MEDIA, GAMMA_ESCALA, SEMILLA, DIAS_VISUALIZACION,
    T_CRITICO_95_GL29, CHI_CRITICO_95_GL9)
from Modelo.generador import GeneradorLCG, prueba_chi_cuadrado
from Modelo.inventario import simular_configuracion

RAIZ = Path(__file__).resolve().parents[1]


def ejecutar_experimentos():
    """RNG de demanda y tiempos de entrega en flujos separados por réplica.
    Se comparten las trayectorias en la misma réplica para comparar alternativas.
    """
    escenarios = [(s, s + INCREMENTO_OBJETIVO) for s in REABASTECIMIENTOS]
    acumulados = {(s, S): [] for s, S in escenarios}
    trazas = {}
    resultados_replicas = []
    for replica in range(REPETICIONES):
        generador_demanda = GeneradorLCG(SEMILLA + replica * 1009 + 37)
        generador_entrega = GeneradorLCG(SEMILLA + replica * 1009 + 503)
        demandas = [generador_demanda.poisson(DEMANDA_MEDIA) for _ in range(DIAS)]
        # Se genera una secuencia por índice de pedido, no por día.
        # DIAS es una cota superior: no es posible hacer más de un pedido diario.
        entregas = [generador_entrega.gamma_entrega(GAMMA_ESCALA) for _ in range(DIAS)]
        for s, S in escenarios:
            resultado = simular_configuracion(s, S, demandas, entregas,
                DIAS_VISUALIZACION if replica == 0 else 0)
            if replica == 0:
                trazas[f'{s}-{S}'] = resultado.pop('traza')
            else:
                resultado.pop('traza')
            acumulados[(s, S)].append(resultado)
            resultados_replicas.append(dict(replica=replica + 1, **resultado))

    resumidos = []
    for s, S in escenarios:
        datos = acumulados[(s, S)]
        costos = [r['costo_anual'] for r in datos]
        media = mean(costos)
        var = variance(costos)
        semiamplitud = T_CRITICO_95_GL29 * math.sqrt(var / REPETICIONES)
        resumidos.append({
            's': s, 'S': S,
            'costo_anual': round(media, 2),
            'varianza': round(var, 2),
            'ic_inf': round(media - semiamplitud, 2),
            'ic_sup': round(media + semiamplitud, 2),
            **{campo: round(mean([r[campo] for r in datos]), 3)
                for campo in ('demanda_atendida_pct', 'no_atendidos_anuales',
                  'vencidos_anuales', 'pedidos_anuales', 'inventario_promedio',
                  'costo_pedidos','costo_almacen','costo_no_atendido','costo_vencimiento')}
        })
    mejor = min(resumidos, key=lambda fila: fila['costo_anual'])
    prueba = prueba_chi_cuadrado(SEMILLA, critico=CHI_CRITICO_95_GL9)
    resultados = dict(parametros=dict(dias=DIAS, replicas=REPETICIONES,
        promedio_demanda=DEMANDA_MEDIA, vida_util=60, semilla=SEMILLA),
        mejor=dict(mejor), escenarios=resumidos, chi_cuadrado=prueba, trazas=trazas)
    return resultados, resultados_replicas


@lru_cache(maxsize=1)
def _trayectorias_primer_replica():
    """Entradas idénticas a la réplica 1 de los 5 escenarios del experimento."""
    rng_d = GeneradorLCG(SEMILLA + 37)
    rng_t = GeneradorLCG(SEMILLA + 503)
    demandas = [rng_d.poisson(DEMANDA_MEDIA) for _ in range(DIAS)]
    entregas = [rng_t.gamma_entrega(GAMMA_ESCALA) for _ in range(DIAS)]
    return demandas, entregas


@lru_cache(maxsize=24)
def obtener_traza_anual(s, S, anio):
    """Solo conserva los 365 días del año pedido; recorre 3650 días reales."""
    if s not in REABASTECIMIENTOS or S != s + INCREMENTO_OBJETIVO:
        raise ValueError('Configuración inválida')
    if not 1 <= anio <= DIAS // 365:
        raise ValueError('Año fuera del horizonte simulado')
    demandas, entregas = _trayectorias_primer_replica()
    inicio = (anio - 1) * 365 + 1
    fin = anio * 365
    return simular_configuracion(s, S, demandas, entregas, (inicio, fin))['traza']


def guardar_resultados(datos, replicas, directorio=None):
    carpeta = Path(directorio or RAIZ / 'resultados')
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / 'resumen.json').write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf8')
    for nombre, filas in [('resumen.csv', datos['escenarios']), ('replicas.csv', replicas)]:
        with (carpeta / nombre).open('w', newline='', encoding='utf8') as f:
            writer = csv.DictWriter(f, fieldnames=filas[0].keys())
            writer.writeheader();writer.writerows(filas)
    with (carpeta / 'chi_cuadrado.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f);writer.writerow(['intervalo','observada','esperada'])
        for i, observado in enumerate(datos['chi_cuadrado']['observados']):
            writer.writerow([f'[{i/10:.1f}, {(i+1)/10:.1f})',observado,datos['chi_cuadrado']['esperado']])
    primer_ano = obtener_traza_anual(60, 110, 1)
    with (carpeta / 'detalle_365_dias.csv').open('w',newline='',encoding='utf8') as f:
        campos=['dia','inventario','demanda','atendidos','no_atendidos','pedidos','recibidos','vencidos']
        writer=csv.DictWriter(f,fieldnames=campos);writer.writeheader()
        writer.writerows({k:r[k] for k in campos} for r in primer_ano)
    return carpeta
