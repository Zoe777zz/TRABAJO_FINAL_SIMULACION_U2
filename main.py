"""Entrada del proyecto: Python puro, sin dependencias obligatorias."""
import argparse
from Controlador.controlador import iniciar_servidor
from Modelo.estadistica import ejecutar_experimentos, guardar_resultados

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description='Inventarios (s,S) Monte Carlo')
    parser.add_argument('--simular',action='store_true',help='recalcular 5 escenarios × 30 repeticiones')
    parser.add_argument('--puerto',type=int,default=8000,help='puerto de la interfaz web')
    args=parser.parse_args()
    if args.simular:
        datos, replicas=ejecutar_experimentos()
        ubicacion=guardar_resultados(datos,replicas)
        print('Resultados guardados en:',ubicacion)
        print('Configuración de menor costo:', datos['mejor'])
        print('Chi-cuadrado:',datos['chi_cuadrado']['estadistico'])
    else:
        iniciar_servidor(args.puerto)
