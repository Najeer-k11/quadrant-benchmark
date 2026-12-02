// Shape of results/aggregated/<label>.json (written by runner/aggregate.py).
export type Latency = Record<'min' | 'avg' | 'p50' | 'p90' | 'p95' | 'p99' | 'p999' | 'max', number | null>;

export type Framework = {
  id: string;
  name: string;
  label: string;
  language: string;
  color: string;
  mode: string;
  summary: {
    rank?: number;
    rps_geomean: number | null;
    rps_peak: number | null;
    rps_by_scenario: Record<string, number | null>;
    latency_ms_headline: Latency;
    p99_ms_by_concurrency: Record<string, number | null>;
    requests_attempted: number;
    failed_requests: number;
    error_pct: number | null;
    cpu_pct_median: number | null;
    mem_idle_pss_mb: number | null;
    mem_peak_pss_mb: number | null;
  };
};

export type BenchmarkData = {
  label: string;
  headline_concurrency: number;
  concurrency: number[];
  scenarios: { id: string; name: string; method: string; path: string }[];
  ranking: string[];
  unranked: string[];
  frameworks: Framework[];
  environment: {
    timestamp_utc: string;
    machine: { cpu: string | null; logical_cpus: number; os: string | null; kernel: string; memory_gb: number };
    config: { server_cpus: string; loader_cpus: string; workers_per_server: number; runs: number; duration_s: number; warmup_s: number };
    runtimes: Record<string, string | null>;
    packages: Record<string, string | null>;
  };
};
