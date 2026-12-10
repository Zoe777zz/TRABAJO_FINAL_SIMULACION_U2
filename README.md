# InventarioLab · Cinco escenarios (s, S) con almacén ilustrado

Proyecto académico de **simulación Monte Carlo** del inventario perecible, con arquitectura **MVC (Modelo, Vista, Controlador)** y principio **KISS**. La maqueta del almacén conserva la perspectiva fija con relieve gráfico; las gráficas de resultados son **2D**.

## Ejecución en Ubuntu

Requiere Python **3.10+**, sin instalar Flask ni dependencias Python para la aplicación. Tras clonar el repositorio o extraer este ZIP, entra en la carpeta del proyecto:

```bash
python3 main.py --simular
python3 main.py
```

Abrir `http://localhost:8000` en Chrome/Chromium. `--simular` recalcula y guarda los resultados en CSV y JSON. Ejecutar las pruebas:

```bash
python3 -m unittest discover -s pruebas -v
```

## Cinco configuraciones seleccionadas

| Escenario | Reabastecimiento s | Objetivo S | Propósito |
|---|---:|---:|---|
| 1 | 40 | 90 | Identificar ventas perdidas con nivel bajo |
| 2 | 60 | 110 | Comparar nivel bajo con mayor disponibilidad |
| 3 | 120 | 170 | Verificar efecto de mantener más unidades |
| 4 | 700 | 750 | Comprobar pérdidas por vencimiento con inventario elevado |
| 5 | 900 | 950 | Comprobar vencimiento y almacenamiento excesivo |

**Importante:** la malla es **no uniforme por diseño**: busca incluir tanto situaciones de escasez como de exceso de productos. Los escenarios 4 y 5 no representan niveles recomendados; son contrastes para estudiar el vencimiento.

Se mantienen **30 réplicas × 3.650 días por escenario**, demanda Poisson(12 productos/día), entregas Gamma(forma 2, escala 1 día), vida útil **fija de 60 días** desde recepción y entrega por FEFO. Se mantiene **S = s + 50**. Las 30 réplicas usan semillas reproducibles; en cada réplica se comparte la misma trayectoria de demanda entre escenarios.

Costos sintéticos: pedido K = 35 u. m./pedido; almacenamiento h = 0,23 u. m./unidad-día; demanda no atendida p = 15 u. m./unidad; caducidad v = 20 u. m./unidad vencida. La caducidad se suma solo cuando los lotes realmente vencen.

## Navegación y datos

En la interfaz puedes escoger una de las cinco configuraciones, elegir año **1 a 10**, seleccionar sus **365 días**, reproducir las fases y consultar lotes/pendientes. **No hay cámara giratoria ni zoom**: es una maqueta estática con cajas en relieve que cambian según el inventario real del día. La tarjeta «Vencidos» puede mostrar **0** en escenarios bajos y cifras positivas en los niveles altos; depende de la simulación. El botón «Ver vencimiento real · día 61» abre el escenario (900, 950), año 1, y muestra un retiro por caducidad **que sí ocurrió en la simulación**; no se usa una demostración ficticia.

Las gráficas de costos y demás indicadores permanecen planas (2D).

## Matemática y validación

- Posición: IP = unidades disponibles + unidades pendientes.
- Pedido: Q = S − IP si IP ≤ s; en otro caso Q = 0.
- Costo diario: C = K × pedidos + h × inventario restante + p × no atendidas + v × vencidas.
- Retiro de lote: al inicio del día de recepción + 60.
- Validación del LCG: prueba **chi-cuadrado** de uniformidad con 10.000 uniformes, 10 intervalos y α = 0,05 (valor crítico 16,919). La prueba no garantiza independencia.

## Archivos principales

- `configuracion.py`: cinco niveles de reabastecimiento y parámetros sintéticos.
- `Modelo/`: generador LCG, Poisson, Gamma, inventario con lotes y costos, estadística.
- `Controlador/`: servidor local y rutas de resultados y trazas por año.
- `Vista/`: HTML, CSS y JavaScript del almacén ilustrado, tablas y gráficas 2D.
- `resultados/`: CSV, JSON de experimentos (150 réplicas) y detalle de 365 días.
- `graficas/`: imágenes 2D correspondientes a estos cinco escenarios.
- `pruebas/`: pruebas de vencimiento, inventario, generador y trazas.

**Consistencia del informe:** al pasar de 9 a 5 escenarios, también deben actualizarse las tablas y el análisis de resultados del informe anterior. No reutilizar los valores de 9 escenarios como si procedieran de esta versión.
