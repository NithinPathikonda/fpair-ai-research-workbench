import { Alert, Button, Skeleton, Stack } from '@mantine/core';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { PromptWorkflow } from '../components/PromptWorkflow';
import { usePromptDeepQuery, usePromptLearnQuery, usePromptQuizQuery } from '../store/api';
import { useAppSelector } from '../store';
import type { PromptResult } from '../types';

/** /prompt/deep?id=… · /prompt/quiz?id=… · /prompt/learn?slug=… · /prompt/session (built from a form, kept in Redux) */
export default function PromptPage() {
  const { kind = '' } = useParams();
  const [sp] = useSearchParams();
  const arg = sp.get('id') ?? sp.get('slug') ?? '';
  const session = useAppSelector((s) => s.ui.session);

  const deep = usePromptDeepQuery(arg, { skip: kind !== 'deep' || !arg });
  const quiz = usePromptQuizQuery(arg, { skip: kind !== 'quiz' || !arg });
  const learn = usePromptLearnQuery(arg, { skip: kind !== 'learn' || !arg });
  const q = kind === 'deep' ? deep : kind === 'quiz' ? quiz : kind === 'learn' ? learn : null;

  if (kind === 'session') {
    if (!session) return <Alert title="No prompt in progress">Build one from <Link to="/ask">Ask</Link>, <Link to="/synth">Synthesize</Link>, <Link to="/tutor">Tutor</Link> or <Link to="/trends">Trends</Link>.</Alert>;
    return <PromptWorkflow prompt={session} promptKey={`session:${session.title}`} />;
  }
  if (!q) return <Alert color="red">Unknown prompt type.</Alert>;
  if (q.error) return <Alert color="red" title="Couldn't build the prompt">{String((q.error as { data?: { detail?: string } })?.data?.detail ?? 'error')}<br /><Button mt="sm" component={Link} to="/" size="xs">Back</Button></Alert>;
  if (q.isLoading || !q.data) {
    return (
      <Stack>
        <Skeleton h={40} w="60%" />
        <Alert variant="light">{kind === 'deep' ? 'Fetching full text (LaTeX first) and building the prompt… the first time can take ~10s.' : 'Building prompt…'}</Alert>
        <Skeleton h={160} radius="lg" /><Skeleton h={160} radius="lg" />
      </Stack>
    );
  }
  return <PromptWorkflow prompt={q.data as PromptResult} promptKey={`${kind}:${arg}`} />;
}
