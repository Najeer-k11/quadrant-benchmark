import React from 'react';
import { AbsoluteFill, Easing, interpolate, Sequence, useCurrentFrame } from 'remotion';
import { BenchmarkData, Framework } from './types';
import { C, clamp, fmtInt, fmtMs, fmtRps, MONO, rise, SANS, sceneOpacity, SCENES } from './theme';

// Every number on screen comes from `data` (the aggregated benchmark JSON).

const ease = Easing.bezier(0.22, 1, 0.36, 1);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

const ordered = (d: BenchmarkData): Framework[] => {
  const byId = Object.fromEntries(d.frameworks.map((f) => [f.id, f]));
  return [...d.ranking, ...d.unranked].map((id) => byId[id]);
};
const isQuadrant = (f: Framework) => f.id.startsWith('quadrant');

const Square: React.FC<{ color: string; size: number; style?: React.CSSProperties }> = ({ color, size, style }) => (
  <div style={{ width: size, height: size, background: color, borderRadius: size * 0.18, flexShrink: 0, ...style }} />
);

const Header: React.FC<{ kicker: string; title: string; frame: number; right?: React.ReactNode }> = ({ kicker, title, frame, right }) => {
  const t = rise(frame, 4);
  return (
    <div style={{ position: 'absolute', left: 120, right: 120, top: 84, display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', opacity: t, transform: `translateY(${(1 - t) * 16}px)` }}>
      <div>
        <div style={{ fontFamily: MONO, fontSize: 22, color: C.muted, letterSpacing: 3, textTransform: 'uppercase' }}>{kicker}</div>
        <div style={{ fontFamily: SANS, fontSize: 60, fontWeight: 700, color: C.text, marginTop: 10, letterSpacing: -1.5 }}>{title}</div>
      </div>
      {right}
    </div>
  );
};

const Footer: React.FC<{ d: BenchmarkData; note: string }> = ({ d, note }) => (
  <div style={{ position: 'absolute', left: 120, right: 120, bottom: 56, display: 'flex', justifyContent: 'space-between', fontFamily: MONO, fontSize: 18, color: C.faint }}>
    <span>{note}</span>
    <span>{d.environment.machine.cpu} · server {d.environment.config.workers_per_server} CPUs · run {d.label}</span>
  </div>
);

// ─── Scene 1: intro ──────────────────────────────────────────────────

const Intro: React.FC<{ d: BenchmarkData }> = ({ d }) => {
  const frame = useCurrentFrame();
  const fws = ordered(d);
  const cfg = d.environment.config;
  const others = fws.filter((f) => !isQuadrant(f)).map((f) => f.name);
  return (
    <AbsoluteFill style={{ opacity: sceneOpacity(frame, SCENES.intro), justifyContent: 'center', paddingLeft: 160 }}>
      <div style={{ display: 'flex', gap: 18, marginBottom: 56 }}>
        {fws.map((f, i) => {
          const t = rise(frame, 6 + i * 5);
          return <Square key={f.id} color={f.color} size={44} style={{ opacity: t, transform: `translateY(${(1 - t) * 30}px) rotate(${(1 - t) * 45}deg)` }} />;
        })}
      </div>
      <div style={{ fontFamily: MONO, fontSize: 26, color: C.muted, letterSpacing: 4, opacity: rise(frame, 20) }}>HTTP FRAMEWORK BENCHMARK</div>
      <div style={{ fontFamily: SANS, fontSize: 128, fontWeight: 800, color: C.text, letterSpacing: -4, lineHeight: 1.05, marginTop: 16, opacity: rise(frame, 26), transform: `translateY(${(1 - rise(frame, 26)) * 24}px)` }}>
        quadrant_server
      </div>
      <div style={{ fontFamily: SANS, fontSize: 44, fontWeight: 500, color: C.muted, marginTop: 18, opacity: rise(frame, 40) }}>
        vs {others.join(' · ')}
      </div>
      <div style={{ fontFamily: MONO, fontSize: 22, color: C.faint, marginTop: 64, opacity: rise(frame, 60), lineHeight: 1.7 }}>
        {d.scenarios.length} scenarios · concurrency {d.concurrency.join(' / ')} · {cfg.runs} × {cfg.duration_s}s runs per cell after {cfg.warmup_s}s warm-up
        <br />
        {d.environment.machine.cpu} · {d.environment.machine.os} · same machine, one server at a time
      </div>
    </AbsoluteFill>
  );
};

// ─── Scene 2: line-up ────────────────────────────────────────────────

const Lineup: React.FC<{ d: BenchmarkData }> = ({ d }) => {
  const frame = useCurrentFrame();
  const fws = ordered(d);
  const versions: Record<string, string | null | undefined> = {
    quadrant: d.environment.packages.quadrant_server, quadrant_dartio: d.environment.packages.quadrant_server,
    axum: d.environment.packages.axum, rocket: d.environment.packages.rocket, gin: d.environment.packages.gin,
    fastify: d.environment.packages.fastify, fastapi: d.environment.packages.fastapi,
    laravel: d.environment.packages['laravel/framework'],
  };
  const cols = 4;
  return (
    <AbsoluteFill style={{ opacity: sceneOpacity(frame, SCENES.lineup) }}>
      <Header kicker="The line-up" title={`${fws.length} servers, identical endpoints`} frame={frame} />
      <div style={{ position: 'absolute', left: 120, right: 120, top: 270, display: 'grid', gridTemplateColumns: `repeat(${cols}, 1fr)`, gap: 28 }}>
        {fws.map((f, i) => {
          const t = rise(frame, 20 + i * 7);
          return (
            <div key={f.id} style={{ background: C.panel, border: `1px solid ${isQuadrant(f) ? f.color : C.line}`, borderRadius: 18, padding: 32, height: 300, opacity: t, transform: `translateY(${(1 - t) * 40}px)`, display: 'flex', flexDirection: 'column' }}>
              <Square color={f.color} size={56} style={{ transform: `scale(${interpolate(t, [0, 1], [0.3, 1])}) rotate(${(1 - t) * 90}deg)` }} />
              <div style={{ fontFamily: SANS, fontSize: 36, fontWeight: 700, color: C.text, marginTop: 28, lineHeight: 1.1 }}>{f.name}</div>
              <div style={{ fontFamily: MONO, fontSize: 20, color: C.muted, marginTop: 10 }}>{f.language}{versions[f.id] ? ` · v${versions[f.id]!.replace(/^v/, '')}` : ''}</div>
              <div style={{ fontFamily: MONO, fontSize: 15, color: C.faint, marginTop: 'auto', lineHeight: 1.45 }}>{f.mode}</div>
            </div>
          );
        })}
      </div>
      <Footer d={d} note={`Same ${d.environment.config.workers_per_server} pinned CPUs and ${d.environment.config.workers_per_server} workers per server`} />
    </AbsoluteFill>
  );
};

// ─── Scene 3: requests per second, leaderboard per scenario ─────────

const RpsRace: React.FC<{ d: BenchmarkData }> = ({ d }) => {
  const frame = useCurrentFrame();
  const fws = ordered(d);
  const scs = d.scenarios;
  const seg = Math.floor((SCENES.rps - 40) / scs.length);
  const k = Math.min(scs.length - 1, Math.max(0, Math.floor((frame - 20) / seg)));
  const t = ease(interpolate(frame - 20 - k * seg, [0, 40], [0, 1], clamp));
  const val = (f: Framework, i: number) => (i < 0 ? 0 : f.summary.rps_by_scenario[scs[i].id] ?? 0);
  const rankIn = (i: number) => {
    const idx = Math.max(i, 0);
    const sorted = [...fws].sort((a, b) => val(b, idx) - val(a, idx));
    return Object.fromEntries(sorted.map((f, r) => [f.id, r]));
  };
  const prevRank = rankIn(k - 1);
  const curRank = rankIn(k);
  const maxOf = (i: number) => Math.max(1, ...fws.map((f) => val(f, Math.max(i, 0))));
  const max = lerp(k === 0 ? maxOf(0) : maxOf(k - 1), maxOf(k), t);
  const rowH = 80;
  const barW = 1060;
  return (
    <AbsoluteFill style={{ opacity: sceneOpacity(frame, SCENES.rps) }}>
      <Header kicker={`Requests per second · ${d.headline_concurrency} connections · median of ${d.environment.config.runs} runs`} title="Throughput" frame={frame} />
      <div style={{ position: 'absolute', left: 120, top: 236, display: 'flex', gap: 12 }}>
        {scs.map((s, i) => (
          <div key={s.id} style={{ fontFamily: MONO, fontSize: 20, padding: '10px 18px', borderRadius: 10, color: i === k ? C.bg : C.muted, background: i === k ? C.text : 'transparent', border: `1px solid ${i === k ? C.text : C.line}` }}>
            {s.name}
          </div>
        ))}
      </div>
      <div style={{ position: 'absolute', left: 120, top: 236, right: 120, textAlign: 'right', fontFamily: MONO, fontSize: 20, color: C.faint, paddingTop: 12 }}>
        {scs[k].method} {scs[k].path}
      </div>
      <div style={{ position: 'absolute', left: 120, right: 120, top: 330 }}>
        {fws.map((f) => {
          const v = lerp(val(f, k - 1), val(f, k), t);
          const y = lerp(k === 0 ? curRank[f.id] : prevRank[f.id], curRank[f.id], t) * rowH;
          const grow = k === 0 ? ease(interpolate(frame, [20, 80], [0, 1], clamp)) : 1;
          const measured = f.summary.rps_by_scenario[scs[k].id] != null;
          return (
            <div key={f.id} style={{ position: 'absolute', top: y, left: 0, right: 0, height: rowH - 18, display: 'flex', alignItems: 'center' }}>
              <Square color={f.color} size={30} />
              <div style={{ width: 450, marginLeft: 22, fontFamily: SANS, fontSize: 28, fontWeight: isQuadrant(f) ? 700 : 500, color: isQuadrant(f) ? C.text : '#C9CCD1', whiteSpace: 'nowrap' }}>{f.name}</div>
              <div style={{ width: barW, height: 44, position: 'relative' }}>
                <div style={{ position: 'absolute', inset: 0, background: '#15171B', borderRadius: 8 }} />
                <div style={{ position: 'absolute', left: 0, top: 0, bottom: 0, width: Math.min(barW, Math.max(6, (v / max) * barW * grow)), background: f.color, borderRadius: 8, opacity: isQuadrant(f) ? 1 : 0.82 }} />
              </div>
              <div style={{ marginLeft: 24, fontFamily: MONO, fontSize: 28, fontWeight: 700, color: C.text, width: 210, textAlign: 'right' }}>
                {measured ? fmtInt(v * grow) : 'n/a'}
              </div>
            </div>
          );
        })}
      </div>
      <Footer d={d} note="Successful (2xx) responses per second; failed requests are not counted" />
    </AbsoluteFill>
  );
};

// ─── Scene 4: latency ────────────────────────────────────────────────

const LatencyScene: React.FC<{ d: BenchmarkData }> = ({ d }) => {
  const frame = useCurrentFrame();
  const fws = ordered(d).filter((f) => f.summary.latency_ms_headline.p99 != null)
    .sort((a, b) => a.summary.latency_ms_headline.p99! - b.summary.latency_ms_headline.p99!);
  const all = fws.flatMap((f) => [f.summary.latency_ms_headline.p50!, f.summary.latency_ms_headline.p99!]);
  const lo = Math.min(...all) / 1.5;
  const hi = Math.max(...all) * 1.2;
  const pos = (v: number) => Math.log(v / lo) / Math.log(hi / lo);
  const barW = 400;
  // P99 vs concurrency chart.
  const concs = d.concurrency;
  const series = fws.map((f) => concs.map((c) => f.summary.p99_ms_by_concurrency[String(c)]));
  const vals = series.flat().filter((v): v is number => v != null);
  const clo = Math.min(...vals) / 1.3;
  const chi = Math.max(...vals) * 1.3;
  const cw = 560, ch = 520;
  const cx = (i: number) => (i / (concs.length - 1)) * cw;
  const cy = (v: number) => ch - (Math.log(v / clo) / Math.log(chi / clo)) * ch;
  const draw = ease(interpolate(frame, [70, 260], [0, 1], clamp));
  const ticks = [0.1, 1, 10, 100, 1000, 10000].filter((v) => v >= clo && v <= chi);
  return (
    <AbsoluteFill style={{ opacity: sceneOpacity(frame, SCENES.latency) }}>
      <Header kicker={`Latency · ${d.headline_concurrency} connections · geometric mean over scenarios · log scale`} title="Lower is better" frame={frame} />
      <div style={{ position: 'absolute', left: 120, top: 270, width: 1060 }}>
        <div style={{ display: 'flex', gap: 28, fontFamily: MONO, fontSize: 20, color: C.muted, marginLeft: 382, marginBottom: 24 }}>
          <span><span style={{ display: 'inline-block', width: 18, height: 10, background: C.muted, opacity: 0.45, marginRight: 10 }} />P50</span>
          <span><span style={{ display: 'inline-block', width: 18, height: 10, background: C.text, marginRight: 10 }} />P99</span>
        </div>
        {fws.map((f, i) => {
          const t = ease(interpolate(frame, [30 + i * 6, 90 + i * 6], [0, 1], clamp));
          const l = f.summary.latency_ms_headline;
          return (
            <div key={f.id} style={{ display: 'flex', alignItems: 'center', height: 76 }}>
              <Square color={f.color} size={24} />
              <div style={{ width: 340, marginLeft: 18, fontFamily: SANS, fontSize: 24, fontWeight: isQuadrant(f) ? 700 : 500, color: isQuadrant(f) ? C.text : '#C9CCD1', whiteSpace: 'nowrap' }}>{f.name}</div>
              <div style={{ width: barW, position: 'relative', height: 46 }}>
                <div style={{ position: 'absolute', left: 0, top: 4, height: 16, width: pos(l.p50!) * barW * t, background: f.color, opacity: 0.4, borderRadius: 4 }} />
                <div style={{ position: 'absolute', left: 0, top: 24, height: 16, width: pos(l.p99!) * barW * t, background: f.color, borderRadius: 4 }} />
              </div>
              <div style={{ marginLeft: 20, fontFamily: MONO, fontSize: 20, color: C.muted, width: 110, opacity: t }}>{fmtMs(l.p50)}</div>
              <div style={{ fontFamily: MONO, fontSize: 22, fontWeight: 700, color: C.text, width: 130, opacity: t }}>{fmtMs(l.p99)}</div>
            </div>
          );
        })}
      </div>
      <div style={{ position: 'absolute', right: 120, top: 270, width: cw + 80 }}>
        <div style={{ fontFamily: MONO, fontSize: 20, color: C.muted, marginBottom: 24, marginLeft: 80 }}>P99 as connections grow (ms, log)</div>
        <svg width={cw + 80} height={ch + 60} style={{ overflow: 'visible' }}>
          <g transform="translate(70,0)">
            {ticks.map((v) => (
              <g key={v}>
                <line x1={0} x2={cw} y1={cy(v)} y2={cy(v)} stroke={C.line} />
                <text x={-14} y={cy(v) + 6} textAnchor="end" fill={C.faint} fontFamily={MONO} fontSize={16}>{v >= 1 ? v : v.toFixed(1)}</text>
              </g>
            ))}
            {concs.map((c, i) => (
              <text key={c} x={cx(i)} y={ch + 36} textAnchor="middle" fill={C.faint} fontFamily={MONO} fontSize={16}>c={c}</text>
            ))}
            {fws.map((f, si) => {
              const pts = series[si].map((v, i) => (v == null ? null : `${cx(i)},${cy(v)}`)).filter(Boolean).join(' ');
              return (
                <polyline key={f.id} points={pts} fill="none" stroke={f.color} strokeWidth={isQuadrant(f) ? 5 : 3}
                  strokeLinejoin="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - draw} opacity={isQuadrant(f) ? 1 : 0.8} />
              );
            })}
          </g>
        </svg>
      </div>
      <Footer d={d} note="Closed-loop latency measured by oha; median of runs" />
    </AbsoluteFill>
  );
};

// ─── Scene 5: final ranking ──────────────────────────────────────────

const Ranking: React.FC<{ d: BenchmarkData }> = ({ d }) => {
  const frame = useCurrentFrame();
  const fws = ordered(d);
  const top = Math.max(...fws.map((f) => f.summary.rps_geomean ?? 0));
  const n = fws.length;
  return (
    <AbsoluteFill style={{ opacity: sceneOpacity(frame, SCENES.ranking) }}>
      <Header kicker={`Overall score · geometric mean of req/s over ${d.scenarios.length} scenarios × ${d.concurrency.length} concurrency levels`} title="Final ranking" frame={frame} />
      <div style={{ position: 'absolute', left: 120, right: 120, top: 260 }}>
        {fws.map((f, i) => {
          const delay = 20 + (n - 1 - i) * 16; // reveal from last place to first
          const t = ease(interpolate(frame, [delay, delay + 40], [0, 1], clamp));
          const v = f.summary.rps_geomean;
          return (
            <div key={f.id} style={{ display: 'flex', alignItems: 'center', height: 88, opacity: t, transform: `translateX(${(1 - t) * -40}px)`, borderRadius: 14, background: isQuadrant(f) ? 'rgba(34,211,238,0.07)' : 'transparent', paddingLeft: 18 }}>
              <div style={{ width: 80, fontFamily: MONO, fontSize: 34, fontWeight: 700, color: i === 0 ? C.text : C.muted }}>{f.summary.rank ? `#${f.summary.rank}` : '—'}</div>
              <Square color={f.color} size={34} />
              <div style={{ width: 480, marginLeft: 22, fontFamily: SANS, fontSize: 32, fontWeight: isQuadrant(f) ? 800 : 600, color: C.text, whiteSpace: 'nowrap' }}>{f.name}</div>
              <div style={{ width: 140, fontFamily: MONO, fontSize: 20, color: C.muted }}>{f.language}</div>
              <div style={{ width: 680, height: 18, background: '#15171B', borderRadius: 9 }}>
                <div style={{ width: `${((v ?? 0) / top) * 100 * t}%`, height: '100%', background: f.color, borderRadius: 9 }} />
              </div>
              <div style={{ marginLeft: 28, fontFamily: MONO, fontSize: 30, fontWeight: 700, color: C.text, width: 220, textAlign: 'right' }}>{v == null ? 'incomplete' : fmtInt(v * t)}</div>
            </div>
          );
        })}
      </div>
      <Footer d={d} note="req/s; higher is better" />
    </AbsoluteFill>
  );
};

// ─── Scene 6: quadrant_server highlight ──────────────────────────────

const Highlight: React.FC<{ d: BenchmarkData }> = ({ d }) => {
  const frame = useCurrentFrame();
  const fws = ordered(d);
  const q = fws.find((f) => f.id === 'quadrant');
  const dio = fws.find((f) => f.id === 'quadrant_dartio');
  if (!q) return null;
  const s = q.summary;
  const ranked = d.ranking.length;
  const competitors = fws.filter((f) => !isQuadrant(f) && f.summary.rps_geomean != null);
  const beats = competitors.filter((f) => f.summary.rps_geomean! < (s.rps_geomean ?? 0)).map((f) => f.name);
  const behind = competitors.filter((f) => f.summary.rps_geomean! > (s.rps_geomean ?? 0)).map((f) => f.name);
  const ratio = dio?.summary.rps_geomean && s.rps_geomean ? s.rps_geomean / dio.summary.rps_geomean : null;
  const count = ease(interpolate(frame, [30, 120], [0, 1], clamp));
  const tiles: [string, string][] = [
    ['Overall score', s.rps_geomean == null ? '—' : `${fmtInt(s.rps_geomean * count)} req/s`],
    ['Peak throughput', s.rps_peak == null ? '—' : `${fmtInt(s.rps_peak * count)} req/s`],
    [`P99 @ ${d.headline_concurrency} conns`, fmtMs(s.latency_ms_headline.p99)],
    ['Failed requests', `${fmtInt(s.failed_requests)} of ${fmtRps(s.requests_attempted)}`],
    ['Memory idle / peak', `${s.mem_idle_pss_mb?.toFixed(0) ?? '—'} / ${s.mem_peak_pss_mb?.toFixed(0) ?? '—'} MB`],
    ['vs default dart:io engine', ratio ? `${ratio.toFixed(2)}×` : '—'],
  ];
  return (
    <AbsoluteFill style={{ opacity: sceneOpacity(frame, SCENES.highlight, 24) }}>
      <div style={{ position: 'absolute', left: 120, right: 120, top: 96, display: 'flex', alignItems: 'center', gap: 32, opacity: rise(frame, 4) }}>
        <Square color={q.color} size={96} style={{ transform: `rotate(${(1 - rise(frame, 4)) * 90}deg)` }} />
        <div>
          <div style={{ fontFamily: SANS, fontSize: 84, fontWeight: 800, color: C.text, letterSpacing: -2 }}>quadrant_server</div>
          <div style={{ fontFamily: MONO, fontSize: 24, color: C.muted, marginTop: 4 }}>v{d.environment.packages.quadrant_server} · Dart · ServerEngine.quadrant · QuadrantCluster</div>
        </div>
        <div style={{ marginLeft: 'auto', textAlign: 'right' }}>
          <div style={{ fontFamily: MONO, fontSize: 22, color: C.muted }}>OVERALL RANK</div>
          <div style={{ fontFamily: SANS, fontSize: 110, fontWeight: 800, color: q.color, lineHeight: 1 }}>#{s.rank ?? '—'}<span style={{ fontSize: 44, color: C.muted }}> of {ranked}</span></div>
        </div>
      </div>
      <div style={{ position: 'absolute', left: 120, right: 120, top: 340, display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 24 }}>
        {tiles.map(([k, v], i) => {
          const t = rise(frame, 24 + i * 6);
          return (
            <div key={k} style={{ background: C.panel, border: `1px solid ${C.line}`, borderRadius: 16, padding: '26px 30px', opacity: t, transform: `translateY(${(1 - t) * 24}px)` }}>
              <div style={{ fontFamily: MONO, fontSize: 19, color: C.muted, textTransform: 'uppercase', letterSpacing: 1.5 }}>{k}</div>
              <div style={{ fontFamily: SANS, fontSize: 48, fontWeight: 700, color: C.text, marginTop: 10 }}>{v}</div>
            </div>
          );
        })}
      </div>
      <div style={{ position: 'absolute', left: 120, right: 120, top: 690, display: 'flex', gap: 16, opacity: rise(frame, 80) }}>
        {d.scenarios.map((sc) => {
          const mine = s.rps_by_scenario[sc.id];
          const rank = 1 + fws.filter((f) => f.id !== q.id && (f.summary.rps_by_scenario[sc.id] ?? 0) > (mine ?? 0)).length;
          return (
            <div key={sc.id} style={{ flex: 1, border: `1px solid ${C.line}`, borderRadius: 12, padding: '18px 20px' }}>
              <div style={{ fontFamily: MONO, fontSize: 18, color: C.muted }}>{sc.name}</div>
              <div style={{ fontFamily: SANS, fontSize: 32, fontWeight: 700, color: C.text, marginTop: 6 }}>{fmtRps(mine)}<span style={{ fontSize: 20, color: C.muted, fontWeight: 500 }}> req/s</span></div>
              <div style={{ fontFamily: MONO, fontSize: 18, color: q.color, marginTop: 4 }}>#{rank} of {fws.length}</div>
            </div>
          );
        })}
      </div>
      <div style={{ position: 'absolute', left: 120, right: 120, top: 880, fontFamily: SANS, fontSize: 28, color: '#C9CCD1', opacity: rise(frame, 120), lineHeight: 1.5 }}>
        {beats.length > 0 && <div>Measured ahead of <b style={{ color: C.text }}>{beats.join(', ')}</b>.</div>}
        {behind.length > 0 && <div>Measured behind <b style={{ color: C.text }}>{behind.join(', ')}</b>.</div>}
      </div>
      <Footer d={d} note={`Measured ${d.environment.timestamp_utc.slice(0, 10)} · data: results/aggregated/${d.label}.json`} />
    </AbsoluteFill>
  );
};

export const Benchmark: React.FC<{ data: BenchmarkData | null }> = ({ data }) => {
  if (!data) return <AbsoluteFill style={{ background: C.bg }} />;
  let from = 0;
  const seq = (len: number, node: React.ReactNode) => {
    const el = <Sequence from={from} durationInFrames={len}>{node}</Sequence>;
    from += len;
    return el;
  };
  return (
    <AbsoluteFill style={{ background: C.bg, fontFamily: SANS }}>
      {seq(SCENES.intro, <Intro d={data} />)}
      {seq(SCENES.lineup, <Lineup d={data} />)}
      {seq(SCENES.rps, <RpsRace d={data} />)}
      {seq(SCENES.latency, <LatencyScene d={data} />)}
      {seq(SCENES.ranking, <Ranking d={data} />)}
      {seq(SCENES.highlight, <Highlight d={data} />)}
    </AbsoluteFill>
  );
};
