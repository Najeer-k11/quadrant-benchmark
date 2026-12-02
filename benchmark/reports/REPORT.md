# HTTP framework benchmark: quadrant_server vs. Axum, Rocket, Gin, Fastify, FastAPI, Laravel

Run `gha-46878158661`, started 2026-12-02T12:11:15+00:00 on one machine. Every number below was measured by the automated runner in this repository; nothing is estimated. Raw oha output for every run is in `results/raw/gha-46878158661/`.

## Overall ranking

Score = geometric mean of the median requests/s over all 6 scenarios × 5 concurrency levels (30 cells). Latency columns are the geometric mean over scenarios at **100 connections**. Errors cover every measured request in every cell.

| # | Framework | Lang | Score (req/s) | Peak req/s | Avg ms | P50 ms | P95 ms | P99 ms | Failed requests | CPU % (median) | Idle MB | Peak MB |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Axum | Rust | 191,767 | 208,179 | 0.509 | 0.473 | 0.645 | 0.748 | 0 (0.000%) | 183 | 1.3 | 18.2 |
| 2 | Rocket | Rust | 131,620 | 148,054 | 0.753 | 0.754 | 1.08 | 1.16 | 0 (0.000%) | 192 | 3.0 | 18.5 |
| 3 | Fastify | Node.js | 119,132 | 145,561 | 0.794 | 0.754 | 1.19 | 1.63 | 0 (0.000%) | 192 | 112.8 | 266.2 |
| 4 | Gin | Go | 95,146 | 126,136 | 1.01 | 0.831 | 2.52 | 3.37 | 0 (0.000%) | 189 | 13.2 | 34.9 |
| 5 | **quadrant_server** | Dart | 82,468 | 92,739 | 1.19 | 1.08 | 1.70 | 2.07 | 0 (0.000%) | 194 | 5.7 | 74.0 |
| 6 | **quadrant_server (dart:io)** | Dart | 50,427 | 56,986 | 1.95 | 1.89 | 2.49 | 3.00 | 0 (0.000%) | 196 | 5.9 | 71.9 |
| 7 | FastAPI | Python | 18,528 | 28,705 | 5.26 | 5.19 | 5.64 | 7.64 | 0 (0.000%) | 199 | 113.0 | 117.0 |
| 8 | Laravel | PHP | 2,442 | 2,762 | 41.11 | 40.64 | 47.30 | 51.26 | 0 (0.000%) | 196 | 200.5 | 238.6 |

CPU %: 100 = one logical CPU; the server budget is 2 logical CPUs (200%). Memory: PSS of the whole server process tree.

### Where quadrant_server stands

- With `ServerEngine.quadrant`, quadrant_server ranks **#5 of 8** by overall throughput (82,468 req/s geometric mean).
- Measured faster overall: Axum, Rocket, Fastify, Gin.
- Measured slower overall: quadrant_server (dart:io), FastAPI, Laravel.
- The opt-in `ServerEngine.quadrant` engine delivered 1.64× the throughput of the default dart:io engine (50,427 req/s, rank #6).
- Per scenario rank at c=100: Plain text #5, JSON #5, Route params #5, Query params #5, JSON body #4, Middleware #5.
- Failed requests: 0 of 44,338,532. Idle memory 5.7 MB, peak 74.0 MB.

## Throughput by scenario (successful req/s, median of runs)

### Plain text — `GET /plaintext`

| Framework | c=10 | c=50 | c=100 | c=250 | c=500 | P99 ms @c=100 | max CV % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 198,710 | 206,626 | 207,121 | 196,879 | 194,154 | 0.682 | 2.0 |
| Rocket | 142,815 | 147,437 | 148,054 | 146,528 | 146,513 | 1.03 | 0.8 |
| Fastify | 106,444 | 145,561 | 140,870 | 135,910 | 121,638 | 1.45 | 21.8 |
| Gin | 114,497 | 125,298 | 126,136 | 123,127 | 102,647 | 2.74 | 3.1 |
| quadrant_server | 90,387 | 92,021 | 92,468 | 90,422 | 82,575 | 1.78 | 2.9 |
| quadrant_server (dart:io) | 51,692 | 56,986 | 56,490 | 53,456 | 52,515 | 2.44 | 8.3 |
| FastAPI | 26,803 | 28,705 | 28,538 | 26,958 | 24,655 | 6.37 | 2.8 |
| Laravel | 2,659 | 2,697 | 2,762 | 2,644 | 2,651 | 47.06 | 2.1 |

### JSON — `GET /json`

| Framework | c=10 | c=50 | c=100 | c=250 | c=500 | P99 ms @c=100 | max CV % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 198,500 | 205,464 | 200,695 | 198,511 | 194,350 | 0.727 | 1.7 |
| Rocket | 141,315 | 144,413 | 143,565 | 143,270 | 136,944 | 1.05 | 1.8 |
| Fastify | 132,812 | 139,683 | 142,680 | 139,195 | 135,301 | 1.51 | 17.0 |
| Gin | 102,246 | 109,477 | 107,791 | 103,199 | 89,767 | 3.18 | 1.1 |
| quadrant_server | 91,216 | 90,820 | 91,449 | 89,419 | 88,652 | 1.99 | 3.4 |
| quadrant_server (dart:io) | 55,221 | 54,587 | 54,499 | 54,940 | 54,970 | 2.81 | 1.7 |
| FastAPI | 24,113 | 24,898 | 24,788 | 23,929 | 22,902 | 7.58 | 2.0 |
| Laravel | 2,717 | 2,508 | 2,477 | 2,507 | 2,643 | 50.80 | 4.0 |

### Route params — `GET /users/12345`

| Framework | c=10 | c=50 | c=100 | c=250 | c=500 | P99 ms @c=100 | max CV % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 197,631 | 208,179 | 204,069 | 198,869 | 194,394 | 0.693 | 1.7 |
| Rocket | 135,873 | 141,087 | 144,136 | 141,584 | 143,100 | 1.10 | 1.8 |
| Fastify | 133,487 | 137,398 | 133,843 | 121,625 | 93,576 | 1.53 | 18.0 |
| Gin | 103,597 | 108,383 | 110,167 | 121,024 | 114,716 | 3.10 | 5.0 |
| quadrant_server | 90,759 | 91,080 | 91,327 | 92,739 | 90,052 | 2.08 | 1.2 |
| quadrant_server (dart:io) | 55,246 | 54,632 | 56,028 | 54,572 | 52,922 | 2.75 | 8.9 |
| FastAPI | 21,358 | 21,910 | 21,327 | 19,934 | 18,612 | 6.37 | 2.5 |
| Laravel | 2,668 | 2,668 | 2,526 | 2,513 | 2,425 | 48.49 | 2.6 |

### Query params — `GET /search?q=benchmark&page=3&limit=25`

| Framework | c=10 | c=50 | c=100 | c=250 | c=500 | P99 ms @c=100 | max CV % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 197,237 | 207,346 | 204,127 | 198,311 | 198,813 | 0.699 | 2.7 |
| Fastify | 126,921 | 130,494 | 131,732 | 120,274 | 107,577 | 1.54 | 10.8 |
| Rocket | 131,921 | 137,242 | 131,665 | 133,567 | 133,791 | 1.16 | 3.0 |
| Gin | 103,343 | 112,520 | 110,944 | 114,715 | 103,886 | 2.99 | 4.5 |
| quadrant_server | 84,045 | 84,216 | 83,765 | 79,271 | 74,603 | 2.03 | 22.6 |
| quadrant_server (dart:io) | 51,205 | 51,788 | 50,353 | 48,905 | 45,714 | 2.84 | 23.8 |
| FastAPI | 16,583 | 16,686 | 16,092 | 15,119 | 14,707 | 8.15 | 1.7 |
| Laravel | 2,330 | 2,260 | 2,269 | 2,236 | 2,303 | 51.94 | 1.3 |

### JSON body — `POST /echo`

| Framework | c=10 | c=50 | c=100 | c=250 | c=500 | P99 ms @c=100 | max CV % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 155,926 | 165,366 | 164,877 | 161,663 | 155,384 | 0.938 | 1.4 |
| Rocket | 107,338 | 108,270 | 107,104 | 110,311 | 109,503 | 1.42 | 1.2 |
| Fastify | 84,200 | 86,135 | 85,608 | 84,535 | 75,939 | 2.34 | 6.5 |
| quadrant_server | 65,124 | 64,979 | 64,467 | 61,627 | 62,813 | 2.47 | 21.4 |
| Gin | 55,345 | 55,733 | 57,652 | 57,164 | 46,749 | 5.21 | 6.1 |
| quadrant_server (dart:io) | 41,056 | 42,164 | 42,936 | 41,518 | 41,356 | 3.43 | 1.9 |
| FastAPI | 14,322 | 14,583 | 13,562 | 13,616 | 13,295 | 8.07 | 4.5 |
| Laravel | 2,293 | 2,205 | 2,352 | 2,363 | 2,384 | 51.18 | 5.0 |

### Middleware — `GET /middleware`

| Framework | c=10 | c=50 | c=100 | c=250 | c=500 | P99 ms @c=100 | max CV % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 191,836 | 197,708 | 197,730 | 188,140 | 184,110 | 0.777 | 1.4 |
| Fastify | 121,396 | 130,074 | 130,257 | 129,643 | 126,638 | 1.57 | 16.1 |
| Rocket | 125,942 | 127,151 | 125,185 | 122,760 | 111,908 | 1.23 | 2.1 |
| Gin | 89,975 | 99,910 | 94,996 | 92,824 | 88,402 | 3.50 | 7.8 |
| quadrant_server | 82,648 | 82,183 | 82,239 | 81,736 | 83,804 | 2.13 | 23.1 |
| quadrant_server (dart:io) | 49,605 | 50,678 | 48,007 | 49,784 | 46,384 | 3.96 | 22.8 |
| FastAPI | 14,196 | 14,460 | 14,282 | 13,043 | 12,665 | 9.81 | 2.6 |
| Laravel | 2,280 | 2,250 | 2,205 | 2,264 | 2,381 | 58.85 | 4.6 |

## Latency at 100 connections (ms, median of runs; max = worst run)

### Plain text

| Framework | Avg | P50 | P90 | P95 | P99 | P99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 0.482 | 0.423 | 0.598 | 0.612 | 0.682 | 2.44 | 4.65 |
| Rocket | 0.674 | 0.676 | 0.917 | 0.965 | 1.03 | 2.95 | 4.89 |
| Fastify | 0.709 | 0.667 | 0.798 | 1.05 | 1.45 | 3.71 | 37.61 |
| Gin | 0.792 | 0.644 | 1.65 | 1.97 | 2.74 | 3.85 | 6.21 |
| quadrant_server | 1.08 | 0.999 | 1.42 | 1.52 | 1.78 | 3.68 | 7.02 |
| quadrant_server (dart:io) | 1.77 | 1.70 | 2.01 | 2.28 | 2.44 | 3.69 | 5.59 |
| FastAPI | 3.50 | 3.49 | 3.79 | 3.85 | 6.37 | 7.51 | 14.33 |
| Laravel | 36.10 | 35.77 | 39.89 | 41.44 | 47.06 | 51.22 | 61.85 |

### JSON

| Framework | Avg | P50 | P90 | P95 | P99 | P99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 0.497 | 0.434 | 0.612 | 0.627 | 0.727 | 3.18 | 6.69 |
| Rocket | 0.695 | 0.698 | 0.946 | 0.996 | 1.05 | 3.03 | 5.80 |
| Fastify | 0.700 | 0.671 | 0.782 | 1.09 | 1.51 | 3.78 | 20.67 |
| Gin | 0.926 | 0.752 | 1.94 | 2.33 | 3.18 | 4.31 | 6.61 |
| quadrant_server | 1.09 | 0.915 | 1.51 | 1.60 | 1.99 | 3.64 | 6.94 |
| quadrant_server (dart:io) | 1.83 | 1.72 | 2.21 | 2.37 | 2.81 | 4.41 | 7.68 |
| FastAPI | 4.03 | 3.99 | 4.13 | 4.19 | 7.58 | 8.21 | 17.64 |
| Laravel | 40.24 | 39.71 | 45.17 | 46.64 | 50.80 | 55.53 | 64.56 |

### Route params

| Framework | Avg | P50 | P90 | P95 | P99 | P99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 0.489 | 0.420 | 0.593 | 0.604 | 0.693 | 3.02 | 6.48 |
| Rocket | 0.692 | 0.692 | 0.944 | 0.997 | 1.10 | 3.02 | 5.18 |
| Fastify | 0.746 | 0.702 | 0.843 | 1.11 | 1.53 | 3.77 | 23.32 |
| Gin | 0.906 | 0.738 | 1.89 | 2.26 | 3.10 | 4.28 | 7.96 |
| quadrant_server | 1.09 | 0.935 | 1.49 | 1.59 | 2.08 | 3.69 | 6.79 |
| quadrant_server (dart:io) | 1.78 | 1.77 | 2.20 | 2.37 | 2.75 | 4.14 | 6.68 |
| FastAPI | 4.68 | 4.56 | 5.13 | 5.28 | 6.37 | 9.85 | 37.68 |
| Laravel | 39.47 | 38.91 | 43.99 | 45.56 | 48.49 | 52.52 | 63.03 |

### Query params

| Framework | Avg | P50 | P90 | P95 | P99 | P99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 0.489 | 0.485 | 0.584 | 0.607 | 0.699 | 3.04 | 5.79 |
| Rocket | 0.758 | 0.759 | 1.03 | 1.09 | 1.16 | 3.03 | 4.41 |
| Fastify | 0.758 | 0.720 | 0.795 | 1.09 | 1.54 | 3.74 | 22.21 |
| Gin | 0.900 | 0.735 | 1.90 | 2.25 | 2.99 | 4.02 | 6.46 |
| quadrant_server | 1.19 | 1.12 | 1.51 | 1.72 | 2.03 | 3.73 | 6.85 |
| quadrant_server (dart:io) | 1.98 | 1.94 | 2.35 | 2.47 | 2.84 | 4.40 | 5.92 |
| FastAPI | 6.21 | 6.10 | 6.63 | 6.78 | 8.15 | 12.78 | 92.22 |
| Laravel | 43.92 | 43.38 | 48.31 | 49.63 | 51.94 | 54.57 | 63.98 |

### JSON body

| Framework | Avg | P50 | P90 | P95 | P99 | P99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 0.605 | 0.597 | 0.783 | 0.806 | 0.938 | 2.85 | 7.03 |
| Rocket | 0.932 | 0.932 | 1.29 | 1.35 | 1.42 | 3.25 | 4.79 |
| Fastify | 1.17 | 1.12 | 1.22 | 1.79 | 2.34 | 3.89 | 33.16 |
| Gin | 1.73 | 1.46 | 3.64 | 4.21 | 5.21 | 7.01 | 13.92 |
| quadrant_server | 1.55 | 1.48 | 1.93 | 2.06 | 2.47 | 3.68 | 5.52 |
| quadrant_server (dart:io) | 2.33 | 2.28 | 2.67 | 2.82 | 3.43 | 4.92 | 7.72 |
| FastAPI | 7.37 | 7.33 | 7.55 | 7.62 | 8.07 | 14.75 | 18.26 |
| Laravel | 42.38 | 42.19 | 47.09 | 48.64 | 51.18 | 55.60 | 65.35 |

### Middleware

| Framework | Avg | P50 | P90 | P95 | P99 | P99.9 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 0.505 | 0.500 | 0.608 | 0.638 | 0.777 | 2.93 | 5.86 |
| Rocket | 0.798 | 0.795 | 1.08 | 1.14 | 1.23 | 3.25 | 5.24 |
| Fastify | 0.766 | 0.724 | 0.792 | 1.11 | 1.57 | 3.68 | 22.98 |
| Gin | 1.05 | 0.856 | 2.22 | 2.63 | 3.50 | 4.75 | 8.29 |
| quadrant_server | 1.21 | 1.11 | 1.64 | 1.75 | 2.13 | 3.56 | 5.70 |
| quadrant_server (dart:io) | 2.08 | 2.00 | 2.49 | 2.69 | 3.96 | 5.45 | 13.83 |
| FastAPI | 6.99 | 6.90 | 7.20 | 7.32 | 9.81 | 14.31 | 19.32 |
| Laravel | 45.20 | 44.52 | 50.82 | 52.66 | 58.85 | 64.31 | 70.14 |

## P99 latency by concurrency (ms, geometric mean over scenarios)

| Framework | c=10 | c=50 | c=100 | c=250 | c=500 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Axum | 0.077 | 0.360 | 0.748 | 2.07 | 5.79 |
| Rocket | 0.124 | 0.577 | 1.16 | 2.93 | 15.07 |
| Fastify | 0.189 | 0.839 | 1.63 | 4.34 | 8.24 |
| Gin | 0.405 | 1.92 | 3.37 | 6.73 | 12.22 |
| quadrant_server | 0.225 | 1.18 | 2.07 | 5.28 | 10.47 |
| quadrant_server (dart:io) | 0.412 | 1.49 | 3.00 | 7.63 | 15.83 |
| FastAPI | 0.886 | 5.00 | 7.64 | 16.06 | 36.26 |
| Laravel | 8.71 | 28.28 | 51.26 | 118 | 219 |

## Throughput by concurrency (req/s, geometric mean over scenarios)

| Framework | c=10 | c=50 | c=100 | c=250 | c=500 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Axum | 189,283 | 197,813 | 195,860 | 189,888 | 186,233 |
| Rocket | 130,283 | 133,558 | 132,489 | 132,356 | 129,458 |
| Fastify | 116,093 | 126,431 | 125,737 | 120,312 | 108,072 |
| Gin | 92,444 | 98,824 | 98,443 | 98,905 | 87,663 |
| quadrant_server | 83,482 | 83,639 | 83,664 | 81,792 | 79,833 |
| quadrant_server (dart:io) | 50,428 | 51,568 | 51,147 | 50,302 | 48,734 |
| FastAPI | 18,966 | 19,507 | 18,999 | 18,045 | 17,215 |
| Laravel | 2,484 | 2,423 | 2,425 | 2,417 | 2,461 |

## Errors

| Framework | Requests | Non-2xx | Transport errors | Error % | Failed runs | Error kinds | Runner / validation issues |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Axum | 104,027,660 | 0 | 0 | 0.0000% | 0 | none | — |
| Rocket | 71,560,940 | 0 | 0 | 0.0000% | 0 | none | — |
| Fastify | 65,028,402 | 0 | 0 | 0.0000% | 0 | none | — |
| Gin | 52,889,065 | 0 | 0 | 0.0000% | 0 | none | — |
| quadrant_server | 44,338,532 | 0 | 0 | 0.0000% | 0 | none | — |
| quadrant_server (dart:io) | 27,074,984 | 0 | 0 | 0.0000% | 0 | none | — |
| FastAPI | 10,400,476 | 0 | 0 | 0.0000% | 0 | none | — |
| Laravel | 1,338,482 | 0 | 0 | 0.0000% | 0 | none | — |

## Resource usage

| Framework | CPU % min | CPU % median | CPU % max | Idle PSS MB | Peak PSS MB | Max load-generator CPU % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Axum | 174 | 183 | 192 | 1.3 | 18.2 | 194 |
| Rocket | 189 | 192 | 194 | 3.0 | 18.5 | 172 |
| Fastify | 161 | 192 | 196 | 112.8 | 266.2 | 160 |
| Gin | 158 | 189 | 194 | 13.2 | 34.9 | 147 |
| quadrant_server | 189 | 194 | 195 | 5.7 | 74.0 | 133 |
| quadrant_server (dart:io) | 190 | 196 | 196 | 5.9 | 71.9 | 117 |
| FastAPI | 198 | 199 | 199 | 113.0 | 117.0 | 52 |
| Laravel | 190 | 196 | 198 | 200.5 | 238.6 | 6 |

## Environment

| Item | Value |
| --- | --- |
| Host | GitHub Actions hosted runner (shared VM) (ubuntu26 20261122.9.1) |
| CPU | AMD EPYC 9V45 96-Core Processor (4 logical CPUs) |
| Memory | 15.6 GB |
| OS / kernel | Ubuntu 26.04.1 LTS / 7.0.0-1020-azure |
| CPU governor / platform profile | None / None |
| On AC power | unknown |
| Server CPUs (taskset) | 0-1 → 2 workers per framework |
| Load-generator CPUs | 2-3 |
| Load generator | oha 1.17.0: oha closed-loop, HTTP/1.1 keep-alive, -w (in-flight requests at the deadline are awaited, not counted as errors) |
| Concurrency levels | 10, 50, 100, 250, 500 |
| Per cell | 3 s warm-up (discarded) + 3 × 6 s measured runs |

### Runtimes and package versions

| Component | Version |
| --- | --- |
| dart | `Dart SDK version: 3.14.2 (stable) (Tue Dec 1 00:07:37 2026 -0800) on "linux_x64"` |
| rustc | `rustc 1.100.1 (20ddd0171 2026-11-25)` |
| go | `None` |
| node | `v26.13.1` |
| python | `Python 3.14.4` |
| php_cli | `8.5.13` |
| frankenphp | `FrankenPHP v1.14.0 PHP 8.6.0 Caddy v2.11.9 h1:bhZtcRKQOq0fuLvEgCdPYvUxXyGn9kzjG4lh2332DTE=` |
| oha | `oha 1.17.0` |
| quadrant_server | `2.7.1` |
| axum | `0.8.9` |
| tokio | `1.54.1` |
| rocket | `0.5.4` |
| gin | `1.12.0` |
| fastify | `5.12.8` |
| fastapi | `0.165.0` |
| uvicorn | `0.55.0` |
| starlette | `1.10.0` |
| laravel/framework | `v13.45.0` |
| laravel/octane | `v2.26.0` |

### Production configuration per framework

| Framework | How it was run |
| --- | --- |
| Axum | cargo --release (lto=fat, codegen-units=1); tokio multi-thread, 2 worker threads |
| Rocket | cargo --release (lto=fat, codegen-units=1); release profile, 2 workers, logging off |
| Fastify | node:cluster with 2 workers, logger off |
| Gin | go build; gin.ReleaseMode, gin.New() + Recovery, GOMAXPROCS=2 |
| quadrant_server | dart compile exe; QuadrantCluster with 2 isolates; ServerEngine.quadrant |
| quadrant_server (dart:io) | dart compile exe; QuadrantCluster with 2 isolates; default ServerEngine.dartIo |
| FastAPI | uvicorn --workers 2 --loop uvloop --http httptools --no-access-log |
| Laravel | APP_ENV=production, APP_DEBUG=false, optimize (config/route/event cache), composer --no-dev --classmap-authoritative; Octane + FrankenPHP worker mode, 2 workers, --max-requests=500 (Octane default) |

## Methodology

- All servers run on the same machine, one at a time; only one server process tree exists during its runs.
  Each server is pinned with `taskset` to the same CPU set and configured for the same number of
  workers/threads/isolates. The load generator and the runner are pinned to a disjoint CPU set.
- Every server implements the identical endpoints of `servers/SPEC.md` and is validated (status, body,
  content type, middleware header) before it is measured. A scenario that fails validation is not measured.
- For each scenario × concurrency cell: one discarded warm-up run, then the measured runs. Reported RPS is
  successful (2xx) responses ÷ run duration, median over runs. Non-2xx responses and transport errors are
  counted as failures and reported, never dropped.
- CPU = CPU time of the server's whole process tree (all workers) ÷ wall time, sampled from `/proc`.
  Memory = PSS summed over the process tree (shared pages counted once), sampled every 0.5 s.

## Limitations

- **Shared cloud VM (when run on GitHub Actions).** Hosted runners are virtual machines on shared hardware:
  vCPUs may be hyperthread siblings of other tenants, so expect more run-to-run noise (see the CV columns)
  and lower absolute numbers than on dedicated hardware. All frameworks were measured in the same job on
  the same VM, so they are comparable with each other, not with results from other machines.
- **Loopback, single machine.** Client and server share one CPU package, memory bus, kernel network stack and
  thermal budget. Results show relative framework overhead, not network-bound production throughput.
- **Laptop CPU.** Hybrid P/E cores, `powersave` governor, turbo and thermal throttling are not controllable
  without root. The average server-CPU clock is recorded per run (`server_cpu_mhz` in the CSVs). Frameworks are
  measured sequentially, so slow drift (temperature, background activity) is not randomised away.
- **Load-generator headroom.** oha is a closed-loop generator; for the fastest servers at low concurrency the
  client round-trip, not the server, can be the limit (see "Max load-generator CPU %"; the generator had
  1200% available). Latency is closed-loop, so it is not corrected for coordinated omission.
- **Hello-world workloads.** No database, no I/O, tiny payloads: this measures framework and runtime overhead.
  Real applications are usually dominated by their own work.
- **Idiomatic, not identical, internals.** Middleware uses each framework's native mechanism (see SPEC.md):
  Rocket uses request guards and FastAPI uses dependencies because neither has per-route middleware. Default
  response headers differ (e.g. Rocket's Shield headers, `date`/`server` headers), so response sizes differ by
  a few dozen bytes.
- **Process models differ.** Fastify (node:cluster) and FastAPI (uvicorn) run separate processes; Laravel runs
  FrankenPHP worker threads under Octane, which recycles each worker after 500 requests (Octane's default).
  Laravel is served by the PHP embedded in FrankenPHP, not the system PHP CLI.
- **HTTP/1.1 only, no TLS.**
- 4 workers per server is a deliberate choice so the generator has 3× the server's CPUs; absolute numbers on
  more cores will be higher, and rankings between frameworks that scale differently could change.

## Reproduce

```bash
cd benchmark
./scripts/run_all.sh            # install tools, build, benchmark, aggregate, report, render video
./scripts/run_all.sh --quick    # 1 short run per cell: pipeline check only, not for publishing
```

See `README.md` for step-by-step commands and options.
