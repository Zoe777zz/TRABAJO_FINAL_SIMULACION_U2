"""Modelo de inventarios (s,S) con lotes FEFO y ventas perdidas.

La traza visual captura el estado REAL de los lotes y los cuatro pasos de cada
jornada. Los cartones de la vista son representaciones agrupadas, no unidades.
"""
from collections import deque
from dataclasses import dataclass
from configuracion import (COSTO_PEDIDO, COSTO_ALMACENAMIENTO,
    COSTO_NO_ATENDIDO, COSTO_VENCIMIENTO, VIDA_UTIL_DIAS)

@dataclass
class Lote:
    vence: int
    cantidad: int
    identificador: int = 1
    recibido: int = 1


def simular_configuracion(s, objetivo, demanda_dias, entrega_por_pedido, dias_traza=0):
    """Revisión diaria: vencimiento -> entrega -> FEFO -> pedido -> costos.

    El inventario inicial entra el día 1 y vence al comenzar el día 61.
    El inventario en posición incluye unidades pendientes de recepción.
    """
    lotes = deque([Lote(1 + VIDA_UTIL_DIAS, objetivo, 1, 1)])
    siguientes_ids = 2
    pendientes = []  # (dia_llegada, unidades)
    unidades = objetivo
    costos_pedido = costos_almacen = costos_perdida = costos_vencimiento = 0.0
    total_demanda = total_atendido = total_no_atendido = total_vencido = 0
    cantidad_pedidos = inventario_acumulado = 0
    traza = []
    indice_entrega = 0

    def capturar():
        return {'lotes': [{'id': l.identificador, 'cantidad': l.cantidad,
                 'vence': l.vence, 'recibido': l.recibido} for l in lotes],
                'pendientes': [{'llega': llegada, 'cantidad': cant}
                              for llegada, cant in pendientes],
                'inventario': unidades}

    if isinstance(dias_traza, tuple):
        inicio_traza, final_traza = dias_traza
    else:
        inicio_traza, final_traza = 1, dias_traza

    for dia, demanda in enumerate(demanda_dias, start=1):
        guardar = inicio_traza <= dia <= final_traza
        vencidos = 0
        retirados = []
        while lotes and lotes[0].vence <= dia:
            lote = lotes.popleft()
            vencidos += lote.cantidad
            unidades -= lote.cantidad
            if guardar:
                retirados.append({'id': lote.identificador, 'cantidad': lote.cantidad})
        total_vencido += vencidos
        costos_vencimiento += vencidos * COSTO_VENCIMIENTO
        if guardar:
            etapa_vencimiento = capturar()

        recibidos_hoy = 0
        recibidos_lotes = []
        nuevos_pendientes = []
        for llegada, cantidad in pendientes:
            if llegada == dia:
                lote = Lote(dia + VIDA_UTIL_DIAS, cantidad, siguientes_ids, dia)
                siguientes_ids += 1
                lotes.append(lote)
                unidades += cantidad
                recibidos_hoy += cantidad
                if guardar:
                    recibidos_lotes.append({'id': lote.identificador, 'cantidad': cantidad})
            else:
                nuevos_pendientes.append((llegada, cantidad))
        pendientes = nuevos_pendientes
        if guardar:
            etapa_recepcion = capturar()

        atendidas = min(unidades, demanda)
        no_atendidas = demanda - atendidas
        unidades -= atendidas
        por_entregar = atendidas
        despachados = []
        while por_entregar:
            lote = lotes[0]
            retirar = min(lote.cantidad, por_entregar)
            lote.cantidad -= retirar
            por_entregar -= retirar
            if guardar:
                despachados.append({'id': lote.identificador, 'cantidad': retirar})
            if lote.cantidad == 0:
                lotes.popleft()
        total_demanda += demanda
        total_atendido += atendidas
        total_no_atendido += no_atendidas
        costos_perdida += no_atendidas * COSTO_NO_ATENDIDO
        if guardar:
            etapa_ventas = capturar()

        pendiente_total = sum(c for _, c in pendientes)
        posicion = unidades + pendiente_total
        pedido = 0
        plazo_pedido = 0
        if posicion <= s:
            pedido = objetivo - posicion
            assert pedido > 0
            plazo_pedido = entrega_por_pedido[indice_entrega]
            indice_entrega += 1
            pendientes.append((dia + plazo_pedido, pedido))
            cantidad_pedidos += 1
            costos_pedido += COSTO_PEDIDO

        inventario_acumulado += unidades
        costos_almacen += COSTO_ALMACENAMIENTO * unidades
        if guardar:
            etapa_pedido = capturar()
            traza.append(dict(dia=dia, inventario=unidades, demanda=demanda,
                atendidos=atendidas, no_atendidos=no_atendidas, pedidos=pedido,
                recibidos=recibidos_hoy, vencidos=vencidos,
                estado_fases=[etapa_vencimiento, etapa_recepcion,
                              etapa_ventas, etapa_pedido],
                retirados=retirados, recibidos_lotes=recibidos_lotes,
                despachados=despachados, plazo_pedido=plazo_pedido))

    costo_total = costos_pedido + costos_almacen + costos_perdida + costos_vencimiento
    anos = len(demanda_dias) / 365.0
    return dict(s=s, S=objetivo, costo_anual=costo_total/anos,
        costo_pedidos=costos_pedido/anos, costo_almacen=costos_almacen/anos,
        costo_no_atendido=costos_perdida/anos, costo_vencimiento=costos_vencimiento/anos,
        demanda_atendida_pct=100*total_atendido/total_demanda if total_demanda else 100,
        no_atendidos_anuales=total_no_atendido/anos,
        vencidos_anuales=total_vencido/anos,
        pedidos_anuales=cantidad_pedidos/anos,
        inventario_promedio=inventario_acumulado/len(demanda_dias),
        traza=traza)
