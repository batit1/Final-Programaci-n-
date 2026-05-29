import time
import random
import statistics
import threading
from dataclasses import dataclass
from typing import Optional
 
# Datos de ejemplo 
 
N_TEAMS = 200
 
def _make_scores() -> dict[str, int]:
    return {f"team_{i:03d}": random.randint(0, 10000) for i in range(N_TEAMS)}
 
SCORES = _make_scores()
 
 
#  Arquitectura A: Sin caché 
 
def get_leaderboard_no_cache(scores: dict[str, int], top_n: int = 20) -> list[dict]:
    """Recalcula en cada request. Simple pero no escala."""
    ranked = sorted(scores.items(), key=lambda x: -x[1])
    return [{"rank": i+1, "team": t, "score": s} for i, (t, s) in enumerate(ranked[:top_n])]
 
 
#  Arquitectura B: Con caché + TTL 
 
class CachedLeaderboard:
    def __init__(self, ttl: float = 30.0):
        self._cache: Optional[list[dict]] = None
        self._built_at: float = 0.0
        self._ttl: float = ttl
        self._lock = threading.Lock()
 
    def _rebuild(self, scores: dict[str, int], top_n: int) -> list[dict]:
        ranked = sorted(scores.items(), key=lambda x: -x[1])
        return [{"rank": i+1, "team": t, "score": s}
                for i, (t, s) in enumerate(ranked[:top_n])]
 
    def get(self, scores: dict[str, int], top_n: int = 20) -> list[dict]:
        now = time.perf_counter()
        # Fast path: caché válida, sin lock
        if self._cache is not None and (now - self._built_at) < self._ttl:
            return self._cache
        # Slow path: reconstruir con lock (solo un thread reconstruye a la vez)
        with self._lock:
            if self._cache is None or (now - self._built_at) >= self._ttl:
                self._cache = self._rebuild(scores, top_n)
                self._built_at = now
        return self._cache
 
    def invalidate(self):
        with self._lock:
            self._cache = None
 
 
CACHE = CachedLeaderboard(ttl=30.0)
 
 
#  Benchmark 
 
def benchmark_single_thread(n_requests: int = 10_000):
    print(f"\n{'='*65}")
    print(f"  LEADERBOARD BENCHMARK — {n_requests:,} requests, hilo único")
    print(f"{'='*65}\n")
 
    # Arch A
    times_a = []
    for _ in range(n_requests):
        t0 = time.perf_counter()
        get_leaderboard_no_cache(SCORES)
        times_a.append((time.perf_counter() - t0) * 1000)
 
    # Arch B (caché con TTL=30s, no expira en el benchmark)
    CACHE.invalidate()
    times_b = []
    for _ in range(n_requests):
        t0 = time.perf_counter()
        CACHE.get(SCORES)
        times_b.append((time.perf_counter() - t0) * 1000)
 
    def stats(label, ts):
        print(f"  {label}")
        print(f"    p50  = {statistics.median(ts):.4f} ms")
        print(f"    p95  = {sorted(ts)[int(len(ts)*0.95)]:.4f} ms")
        print(f"    p99  = {sorted(ts)[int(len(ts)*0.99)]:.4f} ms")
        print(f"    max  = {max(ts):.4f} ms")
        print(f"    RPS  = {1000/statistics.mean(ts):,.0f} req/s")
        print()
 
    stats("Arch A: Sin caché (sort en cada request)", times_a)
    stats("Arch B: Con caché TTL=30s (lectura O(1) después del primer build)", times_b)
 
    speedup = statistics.median(times_a) / statistics.median(times_b)
    print(f"  Speedup de caché vs sin caché: {speedup:.0f}x (mediana)\n")
 
 
def benchmark_concurrent(n_threads: int = 200, requests_per_thread: int = 100):
    """Simula N espectadores refrescando simultáneamente (pico real)."""
    print(f"{'='*65}")
    print(f"  BENCHMARK CONCURRENTE — {n_threads} threads × {requests_per_thread} req")
    print(f"  (simula {n_threads} móviles refrescando en paralelo)")
    print(f"{'='*65}\n")
 
    results_a: list[float] = []
    results_b: list[float] = []
    lock = threading.Lock()
 
    def worker_a():
        times = []
        for _ in range(requests_per_thread):
            t0 = time.perf_counter()
            get_leaderboard_no_cache(SCORES)
            times.append((time.perf_counter() - t0) * 1000)
        with lock:
            results_a.extend(times)
 
    def worker_b():
        times = []
        for _ in range(requests_per_thread):
            t0 = time.perf_counter()
            CACHE.get(SCORES)
            times.append((time.perf_counter() - t0) * 1000)
        with lock:
            results_b.extend(times)
 
    # Arch A concurrente
    threads = [threading.Thread(target=worker_a) for _ in range(n_threads)]
    t0 = time.perf_counter()
    for t in threads: t.start()
    for t in threads: t.join()
    wall_a = time.perf_counter() - t0
 
    # Arch B concurrente
    CACHE.invalidate()
    threads = [threading.Thread(target=worker_b) for _ in range(n_threads)]
    t0 = time.perf_counter()
    for t in threads: t.start()
    for t in threads: t.join()
    wall_b = time.perf_counter() - t0
 
    total = n_threads * requests_per_thread
    print(f"  Arch A (sin caché): wall={wall_a:.2f}s | {total/wall_a:,.0f} req/s total")
    print(f"  Arch B (con caché): wall={wall_b:.2f}s | {total/wall_b:,.0f} req/s total")
    print(f"\n  Arch B es {wall_a/wall_b:.1f}x más rápida bajo carga concurrente\n")
 
    print("  NOTAS:")
    print("  • Con caché, todos los threads leen el mismo objeto Python en memoria.")
    print("  • Sin caché, cada thread ejecuta sorted() sobre N_TEAMS=200 → contención.")
    print("  • En prod: caché en Redis → también funciona con múltiples nodos.")
    print("  • TTL=30s coincide con la frecuencia de reconstrucción del leaderboard.")
    print(f"{'='*65}\n")
 
 
if __name__ == "__main__":
    benchmark_single_thread()
    benchmark_concurrent()

