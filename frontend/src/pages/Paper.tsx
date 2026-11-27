import { Alert, Anchor, Badge, Button, Card, Group, SimpleGrid, Skeleton, Stack, Text, Title } from '@mantine/core';
import { IconBrandGithub, IconExternalLink, IconMessageQuestion, IconQuestionMark, IconSparkles } from '@tabler/icons-react';
import { useEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { PageHead } from '../components/Cards';
import { Html } from '../components/Html';
import { LEVEL_COLORS, paperHref } from '../lib';
import { usePaperQuery } from '../store/api';
import { useAppDispatch } from '../store';
import { visitPaper } from '../store/ui';

export default function PaperPage() {
  const [sp] = useSearchParams();
  const id = sp.get('id') ?? '';
  const { data, isLoading, error } = usePaperQuery(id, { skip: !id });
  const dispatch = useAppDispatch();
  useEffect(() => { if (data) dispatch(visitPaper({ id: data.paper.id, title: data.paper.title })); }, [data, dispatch]);

  if (error) return <Alert color="red" title="Paper not found">{id}</Alert>;
  if (isLoading || !data) return <Stack><Skeleton h={50} /><Skeleton h={300} /></Stack>;
  const p = data.paper;
  const enc = encodeURIComponent(p.id);

  return (
    <>
      <PageHead title={p.title} sub={<>{p.authors} · {p.published} · <Text span ff="monospace" size="xs">{p.id}</Text></>}
        right={<>
          <Button component={Link} to={`/prompt/deep?id=${enc}`} leftSection={<IconSparkles size={16} />} variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>
            {data.note_html ? 'Redo deep-dive' : 'Deep-dive prompt'}
          </Button>
          <Button component={Link} to={`/ask?paper=${enc}`} variant="default" leftSection={<IconMessageQuestion size={16} />}>Ask about it</Button>
          {data.note_html && <Button component={Link} to={`/prompt/quiz?id=${enc}`} variant="default" leftSection={<IconQuestionMark size={16} />}>Quiz me</Button>}
          {p.url && <Button component="a" href={p.url} target="_blank" variant="default" leftSection={<IconExternalLink size={15} />}>Source</Button>}
          {p.code_repo && <Button component="a" href={p.code_repo} target="_blank" variant="default" leftSection={<IconBrandGithub size={15} />}>Code</Button>}
        </>} />

      {p.reasons && <Alert variant="light" mb="md" title="Why it ranked for you">{p.reasons}</Alert>}

      <SimpleGrid cols={{ base: 1, md: 2 }} mb="md">
        <Card withBorder className="glass">
          <Title order={5}>Concepts & mastery</Title>
          <Group gap={6} mt="sm">
            {data.concepts.length ? data.concepts.map((c) => <Badge key={c.key} color={LEVEL_COLORS[c.level]} variant="light">{c.name} · L{c.level}</Badge>)
              : <Text size="sm" c="dimmed">Concepts appear after you save a deep-dive.</Text>}
          </Group>
          <Title order={5} mt="lg">Links</Title>
          {data.links.length ? data.links.map((l) => (
            <Text size="sm" key={`${l.src}${l.dst}${l.kind}`} mt={4}>{l.src} <b>—{l.kind}→</b> <Anchor component={Link} to={paperHref(l.dst)}>{l.dst}</Anchor></Text>
          )) : <Text size="sm" c="dimmed" mt={4}>No cross-paper links yet.</Text>}
        </Card>
        <Card withBorder className="glass">
          <Title order={5}>Related in your workspace</Title>
          <Stack gap={6} mt="sm">
            {data.related.map((r) => (
              <Group key={r.id} gap="xs" wrap="nowrap">
                <Badge variant="light" size="sm" w={48}>{r.score.toFixed(2)}</Badge>
                <Anchor component={Link} to={paperHref(r.id)} size="sm" lineClamp={1} style={{ flex: 1 }}>{r.title}</Anchor>
                {r.note_path && <Badge size="xs" color="teal">studied</Badge>}
              </Group>
            ))}
            {!data.related.length && <Text size="sm" c="dimmed">Nothing related indexed yet.</Text>}
          </Stack>
        </Card>
      </SimpleGrid>

      <Card withBorder className="glass" padding="xl">
        {data.note_html ? <Html html={data.note_html} /> : <><Title order={4} mb="sm">Abstract</Title><Text>{p.abstract}</Text></>}
      </Card>
    </>
  );
}
