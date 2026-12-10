"""LCG, Poisson por producto recursivo y Gamma(2, escala) por rechazo."""
import math

class GeneradorLCG:
    def __init__(self, semilla):
        self.estado = int(semilla) % (2**32)
        self.a = 1664525
        self.c = 1013904223
        self.m = 2**32

    def uniforme(self):
        self.estado = (self.a * self.estado + self.c) % self.m
        return (self.estado + 0.5) / self.m  # Nunca es 0 ni 1.

    def poisson(self, promedio):
        """Método de Knuth: producto sucesivo hasta <= exp(-lambda)."""
        producto, contador, limite = 1.0, 0, math.exp(-promedio)
        while producto > limite:
            producto *= self.uniforme()
            contador += 1
        return contador - 1

    def gamma_entrega(self, escala=1.0):
        """Gamma(k=2,theta) con propuesta exponencial de escala 2theta."""
        while True:
            u1, u2 = self.uniforme(), self.uniforme()
            candidato = -2.0 * escala * math.log(u1)
            prob_aceptacion = (math.e * candidato / (2.0 * escala)) * math.exp(-candidato / (2.0 * escala))
            if u2 <= prob_aceptacion:
                return max(1, math.ceil(candidato))


def prueba_chi_cuadrado(semilla, cantidad=10000, intervalos=10, critico=16.919):
    generador = GeneradorLCG(semilla)
    frecuencias = [0] * intervalos
    for _ in range(cantidad):
        indice = min(int(generador.uniforme() * intervalos), intervalos - 1)
        frecuencias[indice] += 1
    esperado = cantidad / intervalos
    estadistico = sum((observado - esperado)**2 / esperado for observado in frecuencias)
    return {
        'observados': frecuencias,
        'esperado': esperado,
        'estadistico': estadistico,
        'critico': critico,
        'gl': intervalos - 1,
        'alfa': 0.05,
        'no_rechaza_uniformidad': estadistico <= critico,
        'cantidad': cantidad,
    }
