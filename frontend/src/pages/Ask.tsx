import { Alert, Anchor, Button, Card, Group, Stack, Text, TextInput, Textarea, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconBulb, IconMessageQuestion } from '@tabler/icons-react';
import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { PageHead } from '../components/Cards';
import { noteHref, paperHref } from '../lib';
import { useLessonsQuery, usePaperQuery, usePromptAskMutation } from '../store/api';
import { useAppDispatch } from '../store';
import { setSession } from '../store/ui';

const EXAMPLES = [
  'Why do we divide by sqrt(d_k) in attention? What actually goes wrong without it?',
  "What does the KL penalty in RLHF penalize, concretely? I get that it keeps the model close, but close to what and why?",
  'In this paper, why is the abstention metric not just accuracy?',
];

export default function Ask() {
  const [sp] = useSearchParams();
  const paperId = sp.get('paper') ?? '';
  const { data: paper } = usePaperQuery(paperId, { skip: !paperId });
  const { data: lessons } = useLessonsQuery();
  const [question, setQuestion] = useState(sp.get('question') ?? '');
  const [topic, setTopic] = useState(sp.get('topic') ?? '');
  const [build, { isLoading }] = usePromptAskMutation();
  const dispatch = useAppDispatch();
  const nav = useNavigate();

  const submit = async () => {
    try {
      const r = await build({ question, topic, paper: paperId }).unwrap();
      dispatch(setSession(r));
      nav('/prompt/session');
    } catch {
      notifications.show({ color: 'red', title: 'Could not build prompt', message: 'Write your question first.' });
    }
  };

  return (
    <>
      <PageHead title="Clear a confusion"
        sub="Stuck on a term, an equation, a figure, or why something works? Write it the way you'd say it out loud. The prompt pulls in your own notes (and the paper), and the answer is saved as a lesson you'll be quizzed on." />
      <Card withBorder className="glass accent-left" padding="lg">
        <Stack>
          {paper && <Alert variant="light" p="xs">Context paper: <Anchor component={Link} to={paperHref(paper.paper.id)} fw={600}>{paper.paper.title}</Anchor></Alert>}
          <Textarea label="What confuses you?" autosize minRows={5} maxRows={14} autoFocus value={question}
            onChange={(e) => setQuestion(e.currentTarget.value)} placeholder="Say what you DO understand and where it breaks…" />
          <Group gap={6}>
            <IconBulb size={15} color="var(--mantine-color-yellow-5)" />
            {EXAMPLES.map((ex) => <Button key={ex} size="compact-xs" variant="light" color="gray" onClick={() => setQuestion(ex)}>{ex.slice(0, 48)}…</Button>)}
          </Group>
          <Group align="flex-end">
            <TextInput style={{ flex: 1 }} label="Concept for your mastery map (optional)" placeholder="e.g. attention scaling" value={topic} onChange={(e) => setTopic(e.currentTarget.value)} />
            <Button size="md" onClick={submit} loading={isLoading} disabled={!question.trim()} leftSection={<IconMessageQuestion size={18} />}
              variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>Build prompt</Button>
          </Group>
        </Stack>
      </Card>
      <Text size="sm" c="dimmed" mt="md">
        <b>Good questions get better answers:</b> say what you understand and exactly where it stops making sense, and paste the sentence or equation from the paper.
      </Text>
      {!!lessons?.length && (
        <>
          <Title order={4} mt="xl" mb="sm">Recent lessons</Title>
          <Card withBorder className="glass">
            {lessons.map((l) => <Anchor key={l.path} component={Link} to={noteHref(l.path)} display="block" py={4} size="sm">{l.title}</Anchor>)}
          </Card>
        </>
      )}
    </>
  );
}
