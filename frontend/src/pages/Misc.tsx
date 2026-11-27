// Smaller pages: Ideas, Search, Note, Guide.
import {
  Accordion, Alert, Anchor, Badge, Button, Card, Code, Group, Kbd, List, SegmentedControl, SimpleGrid, Skeleton, Stack, Table,
  Text, ThemeIcon, Timeline, Title,
} from '@mantine/core';
import DOMPurify from 'dompurify';
import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { PageHead } from '../components/Cards';
import { Html } from '../components/Html';
import { noteHref, paperHref } from '../lib';
import { useIdeasQuery, useNoteQuery, useSearchQuery } from '../store/api';

const VERDICT_COLOR: Record<string, string> = { BUILD: 'teal', WATCH: 'orange', SKIP: 'red' };

export function Ideas() {
  const { data = [] } = useIdeasQuery();
  const [f, setF] = useState('ALL');
  const shown = data.filter((i) => f === 'ALL' || i.verdict === f);
  return (
    <>
      <PageHead title="Product idea ledger" sub="Every deep-dive and synthesis proposes a bet, judged on Knowledge, Tech, Money and the cheapest test. Kill most of them."
        right={<Button component={Link} to="/synth" variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>Synthesize papers</Button>} />
      <SegmentedControl mb="md" value={f} onChange={setF} data={['ALL', 'BUILD', 'WATCH', 'SKIP'].map((v) => ({ value: v, label: `${v} (${v === 'ALL' ? data.length : data.filter((i) => i.verdict === v).length})` }))} />
      {!shown.length ? <Card withBorder className="glass"><Text c="dimmed">No ideas yet. Deep-dive a paper or run a synthesis to log your first product hypothesis.</Text></Card> : (
        <SimpleGrid cols={{ base: 1, md: 2 }}>
          {shown.map((i) => (
            <Card key={`${i.date}${i.name}`} withBorder className="glass lift">
              <Group justify="space-between" wrap="nowrap" align="flex-start">
                <div><Text fw={700}>{i.name}</Text><Text size="xs" c="dimmed">{i.date} · {i.why}</Text></div>
                <Badge color={VERDICT_COLOR[i.verdict] ?? 'gray'} size="lg">{i.verdict}</Badge>
              </Group>
              <SimpleGrid cols={2} mt="md" spacing="xs">
                {[['Knowledge', i.knowledge], ['Tech & risk', i.tech], ['Buyer & money', i.money], ['Cheapest test', i.test]].map(([k, v]) => (
                  <Card key={k} padding="xs" bg="var(--mantine-color-default-hover)"><Text size="xs" fw={700}>{k}</Text><Text size="xs" c="dimmed">{v || '—'}</Text></Card>
                ))}
              </SimpleGrid>
            </Card>
          ))}
        </SimpleGrid>
      )}
    </>
  );
}

export function Search() {
  const [sp] = useSearchParams();
  const q = sp.get('q') ?? '';
  const { data, isFetching } = useSearchQuery(q, { skip: !q });
  return (
    <>
      <PageHead title={`Search: “${q}”`} sub={<>Your notes and indexed papers. Want live external results? <Link to={`/trends?q=${encodeURIComponent(q)}`}>Search trends →</Link></>} />
      {isFetching ? <Skeleton h={200} /> : (
        <SimpleGrid cols={{ base: 1, md: 2 }}>
          <Card withBorder className="glass">
            <Title order={5} mb="sm">In your notes</Title>
            {data?.notes.map((h) => (
              <div key={h.path} className="row-line" style={{ padding: '6px 0' }}>
                <Anchor component={Link} to={noteHref(h.path)} fw={600} size="sm">{h.title}</Anchor>
                <Text size="xs" c="dimmed" dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(h.snip, { ALLOWED_TAGS: ['mark'] }) }} />
              </div>
            ))}
            {!data?.notes.length && <Text size="sm" c="dimmed">No matching notes yet.</Text>}
          </Card>
          <Card withBorder className="glass">
            <Title order={5} mb="sm">Papers</Title>
            {data?.papers.map((p) => (
              <Group key={p.id} py={4} wrap="nowrap" className="row-line">
                <Anchor component={Link} to={paperHref(p.id)} size="sm" style={{ flex: 1 }} lineClamp={1}>{p.title}</Anchor>
                {p.note_path && <Badge size="xs" color="teal">studied</Badge>}
              </Group>
            ))}
          </Card>
        </SimpleGrid>
      )}
    </>
  );
}

export function NotePage() {
  const [sp] = useSearchParams();
  const path = sp.get('path') ?? '';
  const { data, error } = useNoteQuery(path, { skip: !path });
  if (error) return <Alert color="red" title="Note not found">{path}</Alert>;
  if (!data) return <Skeleton h={400} />;
  const idea = data.fm.idea as Record<string, string> | undefined;
  const concepts = (data.fm.concepts as string[] | undefined) ?? [];
  return (
    <>
      <Text size="xs" ff="monospace" c="dimmed" mb="xs">{data.path}</Text>
      {idea && (
        <Alert variant="light" mb="md" title={<Group gap="xs">Product idea: {idea.name}<Badge color={VERDICT_COLOR[String(idea.verdict).toUpperCase()]}>{String(idea.verdict).toUpperCase()}</Badge></Group>}>
          Cheapest test: {idea.cheapest_test}
        </Alert>
      )}
      {concepts.length > 0 && <Group gap={6} mb="md">{concepts.map((c) => <Badge key={c} variant="light">{c}</Badge>)}</Group>}
      <Card withBorder className="glass" padding="xl"><Html html={data.html} /></Card>
    </>
  );
}

export function Guide() {
  const steps = [
    ['Recall', 'Answer due questions on Tutor first. Retrieval is what makes things stick.'],
    ['Pick one', 'One paper from Today, or one Roadmap concept if the math is unfamiliar.'],
    ['Prompt → Gemini', 'Copy the prompt, paste it into Gemini, and read the answer properly.'],
    ['Ask', "Anything unclear goes on Ask. Don't move on while you're confused."],
    ['Save', "Paste Gemini's answer back: note + recall questions + idea logged."],
    ['Teach back', 'Explain it in 5 sentences on Tutor. Only this raises mastery above L1.'],
  ];
  return (
    <>
      <PageHead title="How to use Research Brain" sub="The app never calls an AI ($0). It builds the best possible prompt, you run it in Gemini, and it files the answer into your brain." />
      <SimpleGrid cols={{ base: 1, md: 2 }} spacing="xl">
        <Card withBorder className="glass" padding="lg">
          <Title order={4} mb="md">The daily loop (~45 min)</Title>
          <Timeline active={6} bulletSize={26} lineWidth={2}>
            {steps.map(([t, d], i) => (
              <Timeline.Item key={t} bullet={<ThemeIcon size={26} radius="xl" variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}><Text size="xs" fw={800}>{i + 1}</Text></ThemeIcon>} title={t}>
                <Text size="sm" c="dimmed">{d}</Text>
              </Timeline.Item>
            ))}
          </Timeline>
        </Card>
        <Stack>
          <Card withBorder className="glass" padding="lg">
            <Title order={4} mb="sm">Side-by-side setup</Title>
            <Text fw={600} size="sm">Antigravity (recommended)</Text>
            <List size="sm" mb="md">
              <List.Item><Code>fpair-env/bin/brain serve</Code>, then open <Code>http://127.0.0.1:8000/app</Code> in its browser.</List.Item>
              <List.Item>Gemini in the agent panel or a second window. The agent can even follow <Code>agent/RUN_QUEUE.md</Code> and ingest answers for you.</List.Item>
            </List>
            <Text fw={600} size="sm">VS Code</Text>
            <List size="sm">
              <List.Item><Kbd>⌘⇧P</Kbd> → <b>Simple Browser: Show</b> → <Code>http://127.0.0.1:8000/app</Code>, drag it to the right half.</List.Item>
              <List.Item>Gemini usually won't load inside Simple Browser because Google blocks embedding, so open it in Chrome next to VS Code.</List.Item>
              <List.Item>In a narrow pane the sidebar collapses into the ☰ menu.</List.Item>
            </List>
          </Card>
          <Card withBorder className="glass" padding="lg">
            <Title order={4} mb="sm">Keyboard</Title>
            <Table withRowBorders={false} verticalSpacing={4}>
              <Table.Tbody>
                <Table.Tr><Table.Td><Kbd>⌘K</Kbd> / <Kbd>/</Kbd></Table.Td><Table.Td><Text size="sm">Search papers and notes, jump anywhere, or turn text into an Ask</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td><Kbd>g</Kbd> + key</Table.Td><Table.Td><Text size="sm">t Today · a Ask · u Tutor · r Roadmap · n Trends · s Synth · i Ideas · g Graph</Text></Table.Td></Table.Tr>
                <Table.Tr><Table.Td>Tutor</Table.Td><Table.Td><Text size="sm"><Kbd>Space</Kbd> reveal · <Kbd>1</Kbd> again · <Kbd>2</Kbd> good · <Kbd>3</Kbd> easy</Text></Table.Td></Table.Tr>
              </Table.Tbody>
            </Table>
          </Card>
        </Stack>
      </SimpleGrid>

      <Title order={3} mt="xl" mb="sm">Common confusions</Title>
      <Accordion variant="separated" radius="md">
        {[
          ["Mastery: why didn't reading make me L3?", 'L0 unseen · L1 recognize · L2 explain · L3 derive/implement · L4 critique & apply. Reading a deep-dive or lesson only sets L1, because reading is not understanding. A graded teach-back raises it further, and L3 needs a derivation or code.'],
          ['Save failed: "No YAML front matter found"', 'You probably mouse-selected Gemini\'s rendered answer. Use its Copy button, or ask: "Re-output the whole answer with the YAML front matter exactly as specified, as raw markdown in one code block." Your paste is kept as a draft, so nothing is lost.'],
          ["Should I trust Gemini's answer?", 'Partly. Prompts force labels: [verified: section/table] vs [hypothesis]. Check every "verified" number against the paper (the Source button).'],
          ['Deep-dive says "abstract-only"', 'The full text could not be fetched (often a paywalled DOI). Drop the PDF into sources/raw/inbox/ and click Fetch latest, or add it by its path.'],
          ['Where does everything live?', 'Plain Markdown you own: library/, synthesis/, tutor/ (lessons, teach-backs, mastery, reviews). brain.db is only an index (`brain index` rebuilds it).'],
          ['Make the prompts fit me', 'Fill in tutor/learner_profile.md. Every prompt includes the filled lines, so Gemini stops over-explaining what you know.'],
        ].map(([q, a]) => (
          <Accordion.Item key={q} value={q} className="glass">
            <Accordion.Control><Text fw={600} size="sm">{q}</Text></Accordion.Control>
            <Accordion.Panel><Text size="sm" c="dimmed">{a}</Text></Accordion.Panel>
          </Accordion.Item>
        ))}
      </Accordion>
    </>
  );
}
