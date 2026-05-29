# Leaderboard Architecture Performance Benchmark

Este proyecto es una suite de pruebas de rendimiento concurrente diseñada en Python para evaluar el impacto de las estrategias de almacenamiento en caché en sistemas de tablas de clasificación (leaderboards) de alto rendimiento. Simula picos de tráfico masivo y compara empíricamente el cálculo en tiempo real frente al acceso optimizado mediante políticas de expiración basadas en tiempo (TTL).

## Propósito del Proyecto

En aplicaciones con una alta tasa de lectura (como juegos multijugador, plataformas de e-learning o eventos en vivo), recalcular las clasificaciones globales en cada petición entrante introduce cuellos de botella severos en la CPU.

Este proyecto demuestra cómo una caché concurrente segura para hilos (thread-safe) con políticas TTL mitiga la degradación del rendimiento, reduce las latencias de cola (p95, p99) y previene fallos del sistema bajo condiciones de alta concurrencia.

---

## Desglose de Arquitecturas

### Arquitectura A: Cómputo en Tiempo Real (Sin Caché)
* **Algoritmo:** Cada petición activa una ordenación completa de los datos en bruto utilizando la función `sorted()` de Python sobre `N_TEAMS` elementos.
* **Complejidad Temporal:** O(N log N) por petición.
* **Comportamiento Concurrente:** Altamente ineficiente. Múltiples hilos compiten activamente por los recursos de la CPU repitiendo exactamente las mismas operaciones matemáticas, amplificando la contención del Global Interpreter Lock (GIL) en Python.

### Arquitectura B: Caché con Bloqueo de Doble Comprobación (Thread-Safe TTL)
* **Algoritmo:** La primera petición procesa la operación de ordenación y almacena el resultado en memoria junto con una marca de tiempo. Las lecturas posteriores acceden directamente al puntero almacenado.
* **Complejidad Temporal:** O(1) en el caso promedio (Fast Path).
* **Mecanismo de Sincronización:** Implementa un `threading.Lock` utilizando el patrón de Bloqueo de Doble Comprobación (Double-Checked Locking). Esto evita el efecto de Estampida de Caché (Cache Stampede o Thundering Herd); cuando la caché expira, solo un hilo adquiere los derechos para reconstruirla mientras los demás esperan de forma segura, evitando picos descontrolados de CPU.

---

## Instalación y Uso

### Prerrequisitos
Este script está diseñado de manera modular utilizando únicamente la biblioteca estándar de Python, lo que garantiza una portabilidad absoluta sin dependencias de terceros.

* Requiere Python 3.9 o superior.

### Instrucciones de Ejecución
1. Clona el repositorio o descarga el script de benchmark:
   ```bash
   git clone [https://github.com/tu-usuario/leaderboard-benchmark.git](https://github.com/tu-usuario/leaderboard-benchmark.git)
   cd leaderboard-benchmark