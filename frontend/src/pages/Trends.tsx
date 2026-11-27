import {
  Alert, Anchor, Badge, Button, Card, Chip, Group, Loader, Select, SimpleGrid, Stack, Text, TextInput, Title,
} from '@mantine/core';
import { IconSearch, IconSparkles } from '@tabler/icons-react';
import { motion } from 'motion/react';
import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { PageHead, StatCard } from '../components/Cards';
import { paperHref } from '../lib';
import { usePromptTrendsMutation, useTrendsQuery } from '../store/api';
import { useAppDispatch } from '../store';
import { setSession } from '../store/ui';

export default function Trends() {
  const [sp, setSp] = useSearchParams();
  const q = sp.get('q') ?? '';
  const source = sp.get('source') ?? 'all';
  const days = Number(sp.get('days') ?? 180);
  const [input, setInput] = useState(q);
  const { data, isFetching } = useTrendsQuery({ q, source, days });
  const [build, { isLoading: building }] = usePromptTrendsMutation();
  const dispatch = useAppDispatch();
  const nav = useNavigate();
  const go = (next: Record<string, string>) => setSp({ q, source, days: String(days), ...next });

  return (
    <>
      <PageHead title="Trends & breakthrough radar" sub="Query any AI/ML or cross-domain topic: latest findings, citations, open code and breakthroughs across arXiv, OpenAlex and your library." />
      <Card withBorder className="glass accent-left" padding="lg">
        <Group align="flex-end" wrap="wrap">
          <TextInput style={{ flex: 1, minWidth: 220 }} leftSection={<IconSearch size={16} />} placeholder="e.g. reasoning models, KV cache, rubber formulation ML"
            value={input} onChange={(e) => setInput(e.currentTarget.value)} onKeyDown={(e) => e.key === 'Enter' && go({ q: input })} />
          <Select w={150} value={source} onChange={(v) => go({ source: v ?? 'all' })} allowDeselect={false}
            data={[{ value: 'all', label: 'All sources' }, { value: 'arxiv', label: 'arXiv' }, { value: 'openalex', label: 'OpenAlex' }, { value: 'local', label: 'My library' }]} />
          <Select w={140} value={String(days)} onChange={(v) => go({ days: v ?? '180' })} allowDeselect={false}
            data={[{ value: '30', label: '30 days' }, { value: '90', label: '90 days' }, { value: '180', label: '6 months' }, { value: '365', label: '1 year' }]} />
          <Button onClick={() => go({ q: input })} variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>Explore</Button>
        </Group>
        <Group gap={6} mt="md">
          <Text size="xs" c="dimmed">Try:</Text>
          {(data?.suggestions ?? []).map((s) => <Chip key={s} size="xs" checked={q === s} onChange={() => { setInput(s); go({ q: s }); }}>{s}</Chip>)}
        </Group>
      </Card>

      {isFetching && q && <Group mt="xl" justify="center"><Loader type="bars" /><Text c="dimmed">Searching sources…</Text></Group>}

      {!isFetching && q && data && (
        <>
          {data.errors.length > 0 && <Alert color="orange" mt="md" title="Some sources failed">{data.errors.join(' · ')}</Alert>}
          <SimpleGrid cols={{ base: 2, md: 4 }} mt="lg">
            <StatCard label="Papers found" value={data.stats.total ?? 0} icon={<IconSearch size={20} />} />
            <StatCard label="Breakthrough signals" value={data.stats.breakthroughs ?? 0} icon={<IconSparkles size={20} />} />
            <StatCard label="With open code" value={data.stats.with_code ?? 0} icon={<IconSparkles size={20} />} />
            <Card withBorder className="glass">
              <Text size="xs" tt="uppercase" fw={700} c="dimmed">Field briefing</Text>
              <Button fullWidth mt="sm" loading={building} disabled={!data.items.length} variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}
                onClick={async () => { dispatch(setSession(await build({ q, source, days }).unwrap())); nav('/prompt/session'); }}>
                Build trends digest
              </Button>
            </Card>
          </SimpleGrid>

          {data.themes.length > 0 && (
            <Card withBorder className="glass" mt="md">
              <Text fw={600} size="sm">Recurring sub-topics: click to pivot</Text>
              <Group gap={6} mt="xs">
                {data.themes.map(([t, c]) => <Badge key={t} variant="light" style={{ cursor: 'pointer' }} onClick={() => { setInput(`${q} ${t}`); go({ q: `${q} ${t}` }); }}>{t} · {c}</Badge>)}
              </Group>
            </Card>
          )}

          <Title order={3} mt="xl" mb="sm">Latest findings</Title>
          {!data.items.length ? <Text c="dimmed">No results. Try broader keywords or a longer window.</Text> : (
            <SimpleGrid cols={{ base: 1, md: 2 }}>
              {data.items.map((p, i) => (
                <motion.div key={p.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: Math.min(i, 12) * 0.03 }}>
                  <Card withBorder className={`glass lift ${p.is_breakthrough ? 'accent-left' : ''}`} h="100%">
                    <Group wrap="nowrap" align="flex-start" gap="sm">
                      <Badge size="lg" radius="sm" variant="light">{p.trend_score.toFixed(2)}</Badge>
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <Anchor component={Link} to={paperHref(p.id)} fw={650} c="var(--mantine-color-text)">{p.title}</Anchor>
                        <Group gap={6} mt={6}>
                          <Badge size="xs" variant="default">{p.source}</Badge>
                          {p.published && <Badge size="xs" variant="default">{p.published}</Badge>}
                          {p.is_breakthrough && <Badge size="xs" color="teal">breakthrough signal</Badge>}
                          {p.code_repo && <Badge size="xs" color="indigo" variant="light">code</Badge>}
                        </Group>
                      </div>
                    </Group>
                    {p.finding && <Text size="sm" mt="sm"><b>Key finding:</b> {p.finding}</Text>}
                    {p.signals.length > 0 && <Text size="xs" c="dimmed" mt={6}>{p.signals.join(' · ')}</Text>}
                    <Group mt="md" gap={6} style={{ marginTop: 'auto', paddingTop: 10 }}>
                      <Button size="xs" component={Link} to={`/prompt/deep?id=${encodeURIComponent(p.id)}`}>Deep-dive</Button>
                      {p.url && <Button size="xs" variant="default" component="a" href={p.url} target="_blank">Source</Button>}
                    </Group>
                  </Card>
                </motion.div>
              ))}
            </SimpleGrid>
          )}
        </>
      )}
      {!q && <Stack mt="xl" align="center"><Text c="dimmed">Pick a topic above to see what's moving.</Text></Stack>}
    </>
  );
}
