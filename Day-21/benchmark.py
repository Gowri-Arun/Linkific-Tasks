"""Measure Day 17's real query path through Day 21's sync and async endpoints."""
import asyncio
import csv
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx


CONCURRENCY_LEVELS = (1, 5, 10)
TRIALS = 3
WARM_UP_REQUESTS = 2
HERE = Path(__file__).parent


def available_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


async def wait_for_server(base_url: str, expected_pid: int, server: subprocess.Popen) -> None:
    async with httpx.AsyncClient() as client:
        for _ in range(50):
            if server.poll() is not None:
                raise RuntimeError("Uvicorn exited before the benchmark started.")
            try:
                response = await client.get(f"{base_url}/api/v2/runtime")
                if response.status_code == 200 and response.json().get("pid") == expected_pid:
                    return
            except httpx.HTTPError:
                pass
            await asyncio.sleep(0.1)
    raise RuntimeError("Uvicorn did not start as the benchmark-owned process.")


async def run_trial(client: httpx.AsyncClient, base_url: str, endpoint: str, concurrency: int) -> tuple[float, float, float]:
    payload = {"question": "When does the Orion project launch?", "session_id": "benchmark", "generation_mode": "extractive"}

    async def request_once() -> float:
        started = time.perf_counter()
        response = await client.post(f"{base_url}{endpoint}", json=payload)
        response.raise_for_status()
        return time.perf_counter() - started

    started = time.perf_counter()
    latencies = await asyncio.gather(*(request_once() for _ in range(concurrency)))
    total_seconds = time.perf_counter() - started
    return sum(latencies) / len(latencies), total_seconds, concurrency / total_seconds


async def warm_up(client: httpx.AsyncClient, base_url: str) -> None:
    for endpoint in ("/api/v1/query", "/api/v2/query"):
        for _ in range(WARM_UP_REQUESTS):
            await run_trial(client, base_url, endpoint, 1)


async def benchmark(base_url: str) -> list[dict[str, str | int | float]]:
    rows: list[dict[str, str | int | float]] = []
    async with httpx.AsyncClient(timeout=60.0, limits=httpx.Limits(max_connections=20)) as client:
        await warm_up(client, base_url)
        for concurrency in CONCURRENCY_LEVELS:
            for trial in range(1, TRIALS + 1):
                endpoints = ["sync-v1", "async-v2"] if trial % 2 else ["async-v2", "sync-v1"]
                measurements = {}
                for name in endpoints:
                    endpoint = "/api/v1/query" if name == "sync-v1" else "/api/v2/query"
                    measurements[name] = await run_trial(client, base_url, endpoint, concurrency)
                sync_total = measurements["sync-v1"][1]
                for name in ("sync-v1", "async-v2"):
                    latency, total, throughput = measurements[name]
                    improvement = 0.0 if name == "sync-v1" else (sync_total - total) / sync_total * 100
                    rows.append({"workload": "real-rag-extractive", "endpoint": name, "concurrency": concurrency, "trial": trial,
                                 "average_latency_ms": round(latency * 1000, 2), "total_execution_ms": round(total * 1000, 2),
                                 "throughput_requests_per_second": round(throughput, 2), "improvement_over_sync_percent": round(improvement, 2)})
    return rows


def legacy_simulated_rows() -> list[dict[str, str]]:
    result_path = HERE / "benchmark_results.csv"
    if not result_path.exists():
        return []
    with result_path.open(newline="", encoding="utf-8") as result_file:
        rows = list(csv.DictReader(result_file))
    if rows and "workload" in rows[0]:
        return [row for row in rows if row["workload"] == "simulated-io-legacy"]
    return [{"workload": "simulated-io-legacy", **row} for row in rows]


def write_results(rows: list[dict[str, str | int | float]]) -> None:
    fields = ["workload", "endpoint", "concurrency", "trial", "average_latency_ms", "total_execution_ms",
              "throughput_requests_per_second", "improvement_over_sync_percent"]
    legacy_rows = legacy_simulated_rows()
    with (HERE / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as result_file:
        writer = csv.DictWriter(result_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(legacy_rows + rows)


def main() -> None:
    port = available_port()
    base_url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        asyncio.run(wait_for_server(base_url, server.pid, server))
        rows = asyncio.run(benchmark(base_url))
        write_results(rows)
        print(f"Verified benchmark server pid {server.pid}; wrote {len(rows)} real RAG rows and retained simulated-I/O rows.")
    finally:
        server.terminate()
        server.wait(timeout=5)


if __name__ == "__main__":
    main()
