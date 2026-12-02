import React from 'react';
import { Composition, staticFile } from 'remotion';
import { Benchmark } from './Benchmark';
import { FPS, TOTAL } from './theme';
import { BenchmarkData } from './types';

// public/benchmark.json is copied there by runner/aggregate.py from the
// measured results; the video has no other data source.
export const RemotionRoot: React.FC = () => (
  <Composition
    id="Benchmark"
    component={Benchmark}
    durationInFrames={TOTAL}
    fps={FPS}
    width={1920}
    height={1080}
    defaultProps={{ data: null as BenchmarkData | null }}
    calculateMetadata={async ({ props }) => {
      const res = await fetch(staticFile('benchmark.json'));
      if (!res.ok) throw new Error('public/benchmark.json missing: run runner/aggregate.py first');
      return { props: { ...props, data: (await res.json()) as BenchmarkData } };
    }}
  />
);
