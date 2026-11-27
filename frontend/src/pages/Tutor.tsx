import {
  Badge, Button, Card, Collapse, Group, Kbd, Progress, RingProgress, SimpleGrid, Skeleton, Stack, Text, TextInput,
  Textarea, Title, Tooltip,
} from '@mantine/core';
import { useHotkeys } from '@mantine/hooks';
import { notifications } from '@mantine/notifications';
import { IconConfetti, IconEye } from '@tabler/icons-react';
import { AnimatePresence, motion } from 'motion/react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { PageHead } from '../components/Cards';
import { LEVEL_COLORS, LEVELS } from '../lib';
import { usePromptGradeMutation, useReviewMutation, useTutorQuery } from '../store/api';
import { useAppDispatch } from '../store';
import { setSession } from '../store/ui';
import type { Review } from '../types';

export default function Tutor() {
  const { data, isLoading } = useTutorQuery(undefined, { refetchOnFocus: true });
  if (isLoading || !data) return <Stack><Skeleton h={40} w="40%" /><Skeleton h={220} radius="lg" /></Stack>;
  return (
    <>
      <PageHead title="Active recall & Feynman tutor" sub="Test yourself without looking. Recall + teach-back is how reading turns into understanding."
        right={<Button component={Link} to="/roadmap" variant="default">Roadmap</Button>} />
      <Flashcards due={data.due_now} upcoming={data.upcoming.length} />
      <TeachBack />
      <Title order={3} mt="xl" mb="sm">Mastery map</Title>
      <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
        {data.mastery.map((r) => (
          <Card key={r.concept} withBorder className="glass lift" padding="md">
            <Group justify="space-between" wrap="nowrap">
              <Text fw={600} size="sm" lineClamp={1}>{r.concept}</Text>
              <Tooltip label={LEVELS[r.level]}><Badge color={LEVEL_COLORS[r.level]} variant="light">L{r.level}</Badge></Tooltip>
            </Group>
            <Progress value={r.level * 25} mt="sm" size="sm" radius="xl" color={LEVEL_COLORS[r.level]} />
            <Text size="xs" c="dimmed" mt={6} lineClamp={2}>{r.evidence || 'Not practiced yet'}{r.touched && ` · ${r.touched}`}</Text>
          </Card>
        ))}
      </SimpleGrid>
      {data.upcoming.length > 0 && (
        <>
          <Title order={3} mt="xl" mb="sm">Upcoming</Title>
          <Card withBorder className="glass">
            {data.upcoming.map((r) => (
              <Group key={r.question} gap="xs" py={5} wrap="nowrap" className="row-line">
                <Badge variant="default" size="sm">{r.due}</Badge><Badge variant="light" size="sm">{r.concept}</Badge>
                <Text size="sm" lineClamp={1}>{r.question}</Text>
              </Group>
            ))}
          </Card>
        </>
      )}
    </>
  );
}

function Flashcards({ due, upcoming }: { due: Review[]; upcoming: number }) {
  const [review] = useReviewMutation();
  const [revealed, setRevealed] = useState(false);
  const [doneCount, setDone] = useState(0);
  const card = due[0];
  const total = due.length + doneCount;

  const grade = (g: 'again' | 'good' | 'easy') => {
    if (!card) return;
    review({ question: card.question, grade: g });
    setDone((n) => n + 1);
    setRevealed(false);
    if (due.length === 1) notifications.show({ color: 'teal', icon: <IconConfetti size={16} />, title: 'All caught up', message: 'Recall done. Now learn something new.' });
  };
  useHotkeys([['space', () => setRevealed((v) => !v)], ['1', () => grade('again')], ['2', () => grade('good')], ['3', () => grade('easy')]]);

  return (
    <>
      <Group justify="space-between" mb="sm">
        <Title order={3}>Due today</Title>
        {card && <Text size="xs" c="dimmed"><Kbd>Space</Kbd> reveal · <Kbd>1</Kbd> again · <Kbd>2</Kbd> good · <Kbd>3</Kbd> easy</Text>}
      </Group>
      <AnimatePresence mode="wait">
        {card ? (
          <motion.div key={card.question} initial={{ opacity: 0, y: 16, rotateX: -8 }} animate={{ opacity: 1, y: 0, rotateX: 0 }}
            exit={{ opacity: 0, x: 60, transition: { duration: 0.2 } }} transition={{ type: 'spring', stiffness: 240, damping: 24 }}>
            <Card withBorder padding="xl" className="glass flashcard">
              <Group justify="space-between">
                <Group gap={6}><Badge variant="light">{card.concept}</Badge><Badge variant="default">step {card.step}</Badge></Group>
                <RingProgress size={46} thickness={4} roundCaps sections={[{ value: total ? (doneCount / total) * 100 : 0, color: 'indigo' }]}
                  label={<Text ta="center" size="xs" fw={700}>{doneCount}/{total}</Text>} />
              </Group>
              <Text fz="lg" fw={650} mt="md">{card.question}</Text>
              <Collapse expanded={revealed}>
                <Card mt="md" withBorder bg="var(--mantine-color-default-hover)"><Text size="sm">{card.answer || '(no stored answer: grade yourself honestly)'}</Text></Card>
              </Collapse>
              <Group mt="lg">
                {!revealed && <Button variant="light" leftSection={<IconEye size={16} />} onClick={() => setRevealed(true)}>Reveal <Kbd ml={6} size="xs">Space</Kbd></Button>}
                <Group gap="xs" ml="auto">
                  <Button color="red" variant="light" onClick={() => grade('again')}>Again <Kbd ml={6} size="xs">1</Kbd></Button>
                  <Button onClick={() => grade('good')}>Good <Kbd ml={6} size="xs">2</Kbd></Button>
                  <Button color="teal" variant="light" onClick={() => grade('easy')}>Easy <Kbd ml={6} size="xs">3</Kbd></Button>
                </Group>
              </Group>
            </Card>
          </motion.div>
        ) : (
          <motion.div key="empty" initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }}>
            <Card withBorder className="glass" padding="xl" ta="center">
              <Text fz={40}>{doneCount ? '🎉' : '✨'}</Text>
              <Text fw={700}>{doneCount ? `Done: ${doneCount} reviewed` : 'Nothing due right now'}</Text>
              <Text size="sm" c="dimmed">{upcoming} question{upcoming === 1 ? '' : 's'} queued for later days.</Text>
              <Group justify="center" mt="md"><Button component={Link} to="/" variant="light">Go to Today</Button></Group>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

function TeachBack() {
  const [concept, setConcept] = useState('');
  const [text, setText] = useState('');
  const [build, { isLoading }] = usePromptGradeMutation();
  const dispatch = useAppDispatch();
  const nav = useNavigate();
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  return (
    <>
      <Title order={3} mt="xl" mb={4}>Feynman teach-back</Title>
      <Text size="sm" c="dimmed" mb="sm">The only way a concept goes above L1: lessons prove you <i>read</i> it, a graded teach-back proves you <i>understand</i> it.</Text>
      <Card withBorder className="glass" padding="lg">
        <Stack>
          <TextInput label="Concept" placeholder="e.g. Bayesian optimization, KV cache" value={concept} onChange={(e) => setConcept(e.currentTarget.value)} />
          <Textarea label="Explain it in ~5 sentences" description="Core idea, why it works, one numeric example or equation, and where it breaks."
            autosize minRows={5} value={text} onChange={(e) => setText(e.currentTarget.value)} />
          <Group justify="space-between">
            <Text size="xs" c={words > 40 ? 'teal' : 'dimmed'}>{words} words</Text>
            <Button loading={isLoading} disabled={!concept.trim() || words < 10}
              onClick={async () => { dispatch(setSession(await build({ concept, teachback: text }).unwrap())); nav('/prompt/session'); }}>
              Build honest grading prompt
            </Button>
          </Group>
        </Stack>
      </Card>
    </>
  );
}
