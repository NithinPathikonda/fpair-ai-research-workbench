import { Affix, Anchor, Badge, Button, Card, Checkbox, Group, SimpleGrid, Stack, Text, TextInput, Title, Transition } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconSparkles } from '@tabler/icons-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { PageHead } from '../components/Cards';
import { noteHref } from '../lib';
import { usePromptSynthMutation, useSynthQuery } from '../store/api';
import { useAppDispatch } from '../store';
import { setSession } from '../store/ui';
import type { Paper } from '../types';

export default function Synth() {
  const { data } = useSynthQuery();
  const [ids, setIds] = useState<string[]>([]);
  const [title, setTitle] = useState('');
  const [build, { isLoading }] = usePromptSynthMutation();
  const dispatch = useAppDispatch();
  const nav = useNavigate();
  const ok = ids.length >= 2 && ids.length <= 4;

  const toggle = (id: string) => setIds((s) => {
    if (s.includes(id)) return s.filter((x) => x !== id);
    if (s.length >= 4) { notifications.show({ color: 'orange', message: 'Max 4 papers: a synthesis needs focus.' }); return s; }
    return [...s, id];
  });
  const submit = async () => {
    dispatch(setSession(await build({ ids, title: title || 'Synthesis' }).unwrap()));
    nav('/prompt/session');
  };

  const list = (papers: Paper[], studied: boolean) => (
    <Stack gap={6}>
      {papers.map((p) => (
        <Card key={p.id} withBorder padding="xs" className={`select-card ${ids.includes(p.id) ? 'selected' : ''}`} onClick={() => toggle(p.id)}>
          <Group wrap="nowrap" gap="sm">
            <Checkbox checked={ids.includes(p.id)} readOnly tabIndex={-1} />
            <Text size="sm" lineClamp={2} style={{ flex: 1 }}>{p.title}</Text>
            <Badge size="xs" variant={studied ? 'filled' : 'default'} color={studied ? 'teal' : 'gray'}>{studied ? 'studied' : p.source}</Badge>
          </Group>
        </Card>
      ))}
      {!papers.length && <Text size="sm" c="dimmed">{studied ? 'No deep-dived papers yet.' : 'No candidates.'}</Text>}
    </Stack>
  );

  return (
    <>
      <PageHead title="Cross-paper synthesis" sub='Pick 2–4 papers to combine mechanisms ("1 + 1 = 10") into a one-page Knowledge / Tech / Money digest with a build / watch / skip verdict.' />
      <TextInput label="Title or product hypothesis" placeholder="e.g. Bayesian optimization + ML force fields for rubber formulation" value={title}
        onChange={(e) => setTitle(e.currentTarget.value)} mb="md" />
      <SimpleGrid cols={{ base: 1, md: 2 }}>
        <Card withBorder className="glass"><Title order={5} mb="sm">Studied (full notes)</Title>{data && list(data.noted, true)}</Card>
        <Card withBorder className="glass"><Title order={5} mb="sm">Top candidates (abstracts only)</Title>{data && list(data.candidates, false)}</Card>
      </SimpleGrid>
      {!!data?.syntheses.length && (
        <>
          <Title order={3} mt="xl" mb="sm">Saved syntheses</Title>
          <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
            {data.syntheses.map((s) => (
              <Card key={s.id} withBorder className="glass lift">
                <Group justify="space-between" wrap="nowrap"><Anchor component={Link} to={noteHref(s.path)} fw={600}>{s.title}</Anchor>
                  {s.verdict && <Badge color={{ build: 'teal', watch: 'orange', skip: 'red' }[s.verdict.toLowerCase()] ?? 'gray'}>{s.verdict}</Badge>}</Group>
              </Card>
            ))}
          </SimpleGrid>
        </>
      )}
      <Affix position={{ bottom: 24, right: 24 }}>
        <Transition transition="slide-up" mounted={ids.length > 0}>
          {(styles) => (
            <Card style={styles} withBorder shadow="xl" radius="lg" className="glass" padding="sm">
              <Group>
                <Text size="sm"><b>{ids.length}</b> / 4 selected {!ok && <Text span c="dimmed">(need 2–4)</Text>}</Text>
                <Button variant="subtle" color="gray" size="xs" onClick={() => setIds([])}>Clear</Button>
                <Button disabled={!ok} loading={isLoading} onClick={submit} leftSection={<IconSparkles size={16} />} variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>
                  Build synthesis prompt
                </Button>
              </Group>
            </Card>
          )}
        </Transition>
      </Affix>
    </>
  );
}
