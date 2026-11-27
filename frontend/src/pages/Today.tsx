import {
  Alert, Button, Card, Checkbox, Code, Group, Loader, SimpleGrid, Skeleton, Stack, Text, TextInput, Title,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  IconArrowRight, IconBooks, IconBrain, IconFilter, IconPlus, IconRefresh, IconRoute, IconSparkles,
} from '@tabler/icons-react';
import { AnimatePresence, motion } from 'motion/react';
import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { PageHead, PaperCard, PctStat, StatCard } from '../components/Cards';
import { brainApi, useAddPaperMutation, useFetchStatusQuery, useStartFetchMutation, useTodayQuery } from '../store/api';
import { useAppDispatch } from '../store';
import type { Paper } from '../types';

export default function Today() {
  const { data, isLoading, error } = useTodayQuery(undefined, { refetchOnFocus: true });
  const [filter, setFilter] = useState('');
  const [codeOnly, setCodeOnly] = useState(false);

  const match = useMemo(() => {
    const words = filter.toLowerCase().split(/\s+/).filter(Boolean);
    return (p: Paper) => (!codeOnly || !!p.code_repo) &&
      words.every((w) => `${p.title} ${p.abstract} ${p.reasons} ${p.source}`.toLowerCase().includes(w));
  }, [filter, codeOnly]);

  if (error) return <Alert color="red" title="Can't reach the brain server">Is <Code>brain serve</Code> running?</Alert>;
  if (isLoading || !data) return <TodaySkeleton />;

  const top = data.top.filter(match);
  const skim = data.skim.filter(match);

  return (
    <>
      <PageHead title="Research Command Center" sub={`First-principles mastery → synthesis → products · Last fetch: ${data.last_fetch}`}
        right={<FetchButton fetching={data.fetching} />} />

      <FetchProgress active={data.fetching} />

      <SimpleGrid cols={{ base: 2, md: 4 }} spacing="md" mb="lg">
        <StatCard label="Papers indexed" value={data.n_papers} icon={<IconBooks size={20} />} sub="arXiv · HF · OpenAlex · DAIR.AI · PDFs" />
        <StatCard label="Deep-dived" value={data.n_notes} icon={<IconSparkles size={20} />} sub="First-principles notes" />
        <PctStat label="Roadmap" value={data.roadmap.overall_pct} icon={<IconRoute size={20} />}
          sub={<>{data.roadmap.mastered}/{data.roadmap.total} mastered · <Link to="/roadmap">open</Link></>} />
        <StatCard label="Reviews due" value={data.due_count} icon={<IconBrain size={20} />}
          sub={data.due_count ? <Link to="/tutor">Answer before new reading</Link> : 'All caught up'} />
      </SimpleGrid>

      <NextStep dueCount={data.due_count} nNotes={data.n_notes} due={data.due} />
      <AddPaper />

      <Group justify="space-between" mt="xl" mb="sm" wrap="wrap">
        <Title order={3}>Must know today</Title>
        <Group gap="sm">
          <TextInput size="xs" placeholder="Filter…" leftSection={<IconFilter size={14} />} value={filter}
            onChange={(e) => setFilter(e.currentTarget.value)} w={190} />
          <Checkbox size="xs" label="has code" checked={codeOnly} onChange={(e) => setCodeOnly(e.currentTarget.checked)} />
          {(filter || codeOnly) && <Text size="xs" c="dimmed">{top.length + skim.length} shown</Text>}
        </Group>
      </Group>
      {data.top.length === 0 ? (
        <Card withBorder className="glass"><Text c="dimmed">No ranked papers yet. Click <b>Fetch latest</b> or explore a topic in <Link to="/trends">Trends</Link>.</Text></Card>
      ) : (
        <SimpleGrid cols={{ base: 1, md: 2 }} spacing="md">
          <AnimatePresence mode="popLayout">
            {top.map((p, i) => <PaperCard key={p.id} p={p} index={i} />)}
          </AnimatePresence>
        </SimpleGrid>
      )}

      {data.skim.length > 0 && (
        <>
          <Title order={3} mt="xl" mb="sm">Worth a skim</Title>
          <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} spacing="md">
            <AnimatePresence mode="popLayout">
              {skim.map((p, i) => <PaperCard key={p.id} p={p} compact index={i} />)}
            </AnimatePresence>
          </SimpleGrid>
        </>
      )}
    </>
  );
}

function FetchButton({ fetching }: { fetching: boolean }) {
  const [start, { isLoading }] = useStartFetchMutation();
  const dispatch = useAppDispatch();
  return (
    <Button leftSection={fetching ? <Loader size={14} color="white" /> : <IconRefresh size={16} />} disabled={fetching} loading={isLoading}
      variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}
      onClick={async () => { await start(); dispatch(brainApi.util.invalidateTags(['Today'])); }}>
      {fetching ? 'Fetching…' : 'Fetch latest'}
    </Button>
  );
}

/** Polls the fetch log while a fetch runs, then refreshes Today. */
function FetchProgress({ active }: { active: boolean }) {
  const dispatch = useAppDispatch();
  const { data } = useFetchStatusQuery(undefined, { skip: !active, pollingInterval: active ? 1200 : 0 });
  const was = useRef(false);
  useEffect(() => {
    if (data?.fetching) was.current = true;
    if (was.current && data && !data.fetching) {
      was.current = false;
      const err = data.log.some((l) => l.startsWith('error'));
      notifications.show({ color: err ? 'orange' : 'teal', title: err ? 'Fetch finished with errors' : 'Fetch complete', message: data.log.at(-1) ?? '' });
      dispatch(brainApi.util.invalidateTags(['Today', 'Synth']));
    }
  }, [data, dispatch]);
  // keep polling Today itself so the flag flips back when done
  useTodayQuery(undefined, { pollingInterval: active ? 2500 : 0 });
  return (
    <AnimatePresence>
      {active && (
        <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}>
          <Card withBorder className="glass fetch-card" mb="lg">
            <Group gap="sm"><Loader size="sm" type="dots" /><Text fw={600}>Fetching arXiv · HF Daily · OpenAlex · DAIR.AI · inbox PDFs</Text>
              <Text size="xs" c="dimmed" ml="auto">{data?.log.length ?? 0} steps</Text></Group>
            <Stack gap={2} mt="sm" className="fetch-log">
              <AnimatePresence initial={false}>
                {(data?.log ?? []).slice(-6).map((l, i) => (
                  <motion.div key={`${i}-${l}`} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }}>
                    <Text size="xs" ff="monospace" c="dimmed">{l}</Text>
                  </motion.div>
                ))}
              </AnimatePresence>
            </Stack>
          </Card>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

function NextStep({ dueCount, nNotes, due }: { dueCount: number; nNotes: number; due: { concept: string; question: string }[] }) {
  if (dueCount > 0) {
    return (
      <Card withBorder className="glass accent-left" mb="md">
        <Group justify="space-between" wrap="wrap">
          <div>
            <Text fw={700}>Recall first: {dueCount} question{dueCount > 1 ? 's' : ''} due</Text>
            <Text size="sm" c="dimmed">Retrieval before new reading is what makes knowledge stick.</Text>
            {due.slice(0, 2).map((r) => <Text key={r.question} size="sm" mt={4}>• <b>{r.concept}:</b> {r.question}</Text>)}
          </div>
          <Button component={Link} to="/tutor" rightSection={<IconArrowRight size={16} />}>Review now</Button>
        </Group>
      </Card>
    );
  }
  return (
    <Card withBorder className="glass accent-left" mb="md">
      <Group justify="space-between" wrap="wrap" gap="sm">
        <Text size="sm" style={{ flex: 1, minWidth: 240 }}>
          {nNotes === 0
            ? <><b>Start here:</b> pick <i>one</i> paper below and click <b>Deep-dive</b>. If its math feels foreign, do the matching <Link to="/roadmap">Roadmap</Link> lesson first.</>
            : <><b>Next:</b> deep-dive one paper, or teach back your last one on <Link to="/tutor">Tutor</Link>. Stuck? <Link to="/ask">Ask</Link>.</>}
        </Text>
        <Button component={Link} to="/guide" variant="default" size="xs">How this works</Button>
      </Group>
    </Card>
  );
}

function AddPaper() {
  const [ref, setRef] = useState('');
  const [add, { isLoading }] = useAddPaperMutation();
  const nav = useNavigate();
  const submit = async () => {
    if (!ref.trim()) return;
    try {
      const { id } = await add(ref.trim()).unwrap();
      notifications.show({ color: 'teal', title: 'Paper added', message: id });
      nav(`/paper?id=${encodeURIComponent(id)}`);
    } catch (e: unknown) {
      const d = (e as { data?: { detail?: string } })?.data?.detail;
      notifications.show({ color: 'red', title: 'Could not add paper', message: d ?? 'Check the ID / DOI / path.' });
    }
  };
  return (
    <Group gap="xs" wrap="nowrap">
      <TextInput style={{ flex: 1 }} placeholder="Add any paper: arXiv ID/URL, DOI, or local .pdf path" value={ref}
        onChange={(e) => setRef(e.currentTarget.value)} onKeyDown={(e) => e.key === 'Enter' && submit()} />
      <Button leftSection={<IconPlus size={16} />} onClick={submit} loading={isLoading} variant="default">Add</Button>
    </Group>
  );
}

function TodaySkeleton() {
  return (
    <Stack>
      <Skeleton h={40} w="50%" radius="md" />
      <SimpleGrid cols={{ base: 2, md: 4 }}>{[0, 1, 2, 3].map((i) => <Skeleton key={i} h={110} radius="lg" />)}</SimpleGrid>
      <SimpleGrid cols={{ base: 1, md: 2 }}>{[0, 1, 2, 3].map((i) => <Skeleton key={i} h={240} radius="lg" />)}</SimpleGrid>
    </Stack>
  );
}
