import { Badge, Card, Group, Text, useComputedColorScheme } from '@mantine/core';
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { DataSet, Network } from 'vis-network/standalone';
import { PageHead } from '../components/Cards';

interface GNode { id: string; label: string; title: string; group: string; url?: string }

export default function Graph() {
  const el = useRef<HTMLDivElement>(null);
  const nav = useNavigate();
  const scheme = useComputedColorScheme('dark');
  const [empty, setEmpty] = useState(false);

  useEffect(() => {
    let net: Network | undefined;
    fetch('/api/graph').then((r) => r.json()).then((d: { nodes: GNode[]; edges: object[] }) => {
      if (!el.current) return;
      if (!d.nodes.length) { setEmpty(true); return; }
      const dark = scheme === 'dark';
      const text = dark ? '#e2e8f0' : '#0f172a';
      const surface = dark ? '#1a2133' : '#f1f5f9';
      const lvl = ['#94a3b8', '#ef4444', '#f59e0b', '#6366f1', '#14b8a6'];
      const groups: Record<string, object> = {
        paper: { shape: 'dot', size: 16, color: '#6366f1' },
        synthesis: { shape: 'diamond', size: 20, color: '#14b8a6' },
        unread: { shape: 'dot', size: 8, color: '#64748b' },
        ...Object.fromEntries(lvl.map((c, i) => [`L${i}`, { shape: 'box', margin: 6, color: { background: surface, border: c }, borderWidth: 2 }])),
      };
      net = new Network(el.current, { nodes: new DataSet(d.nodes), edges: new DataSet(d.edges as never[]) }, {
        groups,
        nodes: { font: { color: text, size: 12 } },
        edges: { color: dark ? '#334155' : '#cbd5e1', font: { size: 9, color: '#64748b', strokeWidth: 0 }, smooth: { enabled: true, type: 'continuous', roundness: 0.4 } },
        physics: { barnesHut: { gravitationalConstant: -4000, springLength: 130 }, stabilization: { iterations: 150 } },
        interaction: { hover: true, tooltipDelay: 120 },
      });
      net.on('click', (p: { nodes: string[] }) => {
        const n = d.nodes.find((x) => x.id === p.nodes[0]);
        if (n?.url) nav(n.url.startsWith('/paper/') ? `/paper?id=${encodeURIComponent(n.url.slice(7))}` : n.url);
      });
    });
    return () => net?.destroy();
  }, [scheme, nav]);

  return (
    <>
      <PageHead title="Knowledge graph" sub="Papers you studied, the concepts they teach (border = your mastery level), syntheses, and links between them. Click a node to open it." />
      <Group gap={6} mb="sm">
        <Badge color="indigo">paper</Badge><Badge color="teal">synthesis</Badge>
        {['L1', 'L2', 'L3', 'L4'].map((l, i) => <Badge key={l} variant="outline" color={['red', 'orange', 'indigo', 'teal'][i]}>concept {l}</Badge>)}
      </Group>
      <Card withBorder className="glass" p={0} h="72vh">
        {empty ? <Text p="xl" c="dimmed">The graph is empty. Save a deep-dive or a roadmap lesson and it starts growing.</Text> : <div ref={el} style={{ height: '100%' }} />}
      </Card>
    </>
  );
}
