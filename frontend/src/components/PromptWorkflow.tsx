// The core loop, as a 3-step stepper: copy prompt → read in Gemini → paste answer back and save.
// The pasted answer is a Redux draft (persisted), so leaving the page to go to Gemini loses nothing.
import {
  Accordion, Alert, Anchor, Badge, Button, Card, Code, CopyButton, Group, List, Paper, ScrollArea, Stack,
  Stepper, Text, Textarea, ThemeIcon, Title,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  IconAlertTriangle, IconBrandGoogle, IconCheck, IconCopy, IconDownload, IconExternalLink, IconSparkles,
} from '@tabler/icons-react';
import { motion } from 'motion/react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { copyText, download, fmt, looksLikeAnswer, noteHref } from '../lib';
import { useIngestMutation } from '../store/api';
import { useAppDispatch, useAppSelector } from '../store';
import { resetPrompt, setDraft, setProgress } from '../store/ui';
import type { IngestResult, PromptResult } from '../types';

export function PromptWorkflow({ prompt, promptKey }: { prompt: PromptResult; promptKey: string }) {
  const dispatch = useAppDispatch();
  const draft = useAppSelector((s) => s.ui.drafts[promptKey] ?? '');
  const step = useAppSelector((s) => s.ui.progress[promptKey] ?? 0);
  const [ingest, { isLoading }] = useIngestMutation();
  const [result, setResult] = useState<IngestResult | null>(null);
  const tokens = Math.round(prompt.full.length / 4);

  const doCopy = async (text: string, label = 'Prompt') => {
    const ok = await copyText(text);
    if (ok) {
      dispatch(setProgress({ key: promptKey, step: 1 }));
      notifications.show({ color: 'teal', icon: <IconCheck size={16} />, title: `${label} copied`, message: 'Paste it into Gemini, then come back here.' });
    } else {
      notifications.show({ color: 'orange', title: 'Clipboard blocked', message: 'Open "Preview" below, click in the text, press ⌘A then ⌘C.' });
    }
  };

  const save = async () => {
    const r: IngestResult = await ingest(draft).unwrap().catch((e) => ({ ok: false, problems: [String(e?.data?.detail ?? e?.error ?? 'Save failed')] }));
    setResult(r);
    if (r.ok) {
      dispatch(resetPrompt(promptKey));
      dispatch(setProgress({ key: promptKey, step: 3 }));
      notifications.show({ color: 'teal', icon: <IconSparkles size={16} />, title: 'Saved to your brain', message: (r.messages ?? []).join(' · ') || 'Note filed.' });
    }
  };

  if (result?.ok) return <Saved result={result} />;
  const looksOk = draft ? looksLikeAnswer(draft) : null;

  return (
    <Stack gap="lg">
      <div>
        <Title order={2} className="gradient-title">{prompt.title}</Title>
        {prompt.hint && <Text c="dimmed" size="sm" mt={4}>{prompt.hint}</Text>}
      </div>

      <Stepper active={draft ? 2 : step} size="sm" allowNextStepsSelect={false}>
        <Stepper.Step label="Copy prompt" description={`~${fmt(tokens)} tokens`} />
        <Stepper.Step label="Read in Gemini" description="this is the learning" />
        <Stepper.Step label="Paste back & save" description="note + recall + ideas" />
      </Stepper>

      <Card withBorder padding="lg" className="glass">
        <Group justify="space-between" wrap="wrap">
          <Group gap="sm">
            <ThemeIcon size={34} radius="xl" variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>1</ThemeIcon>
            <div>
              <Text fw={650}>Copy the prompt</Text>
              <Text size="xs" c="dimmed">
                {fmt(prompt.full.length)} chars · ~{fmt(tokens)} tokens
                {prompt.full.length > 400_000 && <Text span c="orange"> · very long: use the parts below</Text>}
              </Text>
            </div>
          </Group>
          <Button size="md" leftSection={<IconCopy size={18} />} variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}
            onClick={() => doCopy(prompt.full)}>
            Copy prompt
          </Button>
        </Group>
        <Accordion variant="contained" mt="md" chevronPosition="left">
          <Accordion.Item value="preview">
            <Accordion.Control><Text size="sm">Preview / download</Text></Accordion.Control>
            <Accordion.Panel>
              <ScrollArea h={260} type="auto"><Code block className="prompt-preview">{prompt.full}</Code></ScrollArea>
              <Button mt="xs" size="xs" variant="default" leftSection={<IconDownload size={14} />} onClick={() => download(prompt.full, 'prompt.md')}>Download .md</Button>
            </Accordion.Panel>
          </Accordion.Item>
          {prompt.parts.length > 1 && (
            <Accordion.Item value="parts">
              <Accordion.Control><Text size="sm">Gemini said it's too long? Send {prompt.parts.length} parts instead</Text></Accordion.Control>
              <Accordion.Panel>
                <Text size="xs" c="dimmed" mb="xs">Paste them in order in the same chat; the model replies "received" until the last one.</Text>
                <Group gap="xs">
                  {prompt.parts.map((p, i) => (
                    <Button key={i} size="xs" variant="light" onClick={() => doCopy(p, `Part ${i + 1}`)}>
                      Copy part {i + 1}/{prompt.parts.length} · {fmt(p.length)}
                    </Button>
                  ))}
                </Group>
              </Accordion.Panel>
            </Accordion.Item>
          )}
        </Accordion>
      </Card>

      <Card withBorder padding="lg" className="glass">
        <Group justify="space-between" wrap="wrap">
          <Group gap="sm">
            <ThemeIcon size={34} radius="xl" variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>2</ThemeIcon>
            <div>
              <Text fw={650}>Paste it into Gemini and read the answer properly</Text>
              <Text size="xs" c="dimmed">Answer its Feynman questions in your head before moving on.</Text>
            </div>
          </Group>
          <Button component="a" href="https://gemini.google.com/app" target="_blank" rel="noopener" variant="default"
            leftSection={<IconBrandGoogle size={16} />} rightSection={<IconExternalLink size={14} />}>
            Open Gemini
          </Button>
        </Group>
        <Alert mt="md" variant="light" color="indigo" title="Copying the answer back">
          Use Gemini's own <b>Copy</b> button under its reply. Mouse-selecting the rendered text drops the <Code>---</Code> lines
          and YAML header, and the save will fail.
        </Alert>
      </Card>

      <Card withBorder padding="lg" className="glass">
        <Group gap="sm" mb="sm">
          <ThemeIcon size={34} radius="xl" variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>3</ThemeIcon>
          <div>
            <Text fw={650}>Paste Gemini's answer and save</Text>
            <Text size="xs" c="dimmed">Your paste is kept as a draft, even if you leave this page.</Text>
          </div>
        </Group>
        <Textarea
          autosize minRows={8} maxRows={22}
          placeholder={'Paste the full answer. It should start with:\n---\ntype: ...'}
          value={draft}
          onChange={(e) => dispatch(setDraft({ key: promptKey, text: e.currentTarget.value }))}
          styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)', fontSize: 13 } }}
        />
        {looksOk !== null && (
          <motion.div initial={{ opacity: 0, y: -4 }} animate={{ opacity: 1, y: 0 }}>
            <Text size="sm" mt={6} c={looksOk ? 'teal' : 'orange'}>
              {looksOk ? '✓ YAML header found, ready to save.'
                : '⚠ No "---" / "type:" header found. Use Gemini\'s Copy button, or ask it to "re-output with the YAML front matter exactly as specified".'}
            </Text>
          </motion.div>
        )}
        {result && !result.ok && (
          <Alert mt="md" color="red" icon={<IconAlertTriangle />} title="Nothing was saved: fix these and try again">
            <List size="sm">{(result.problems ?? []).map((p) => <List.Item key={p}>{p}</List.Item>)}</List>
          </Alert>
        )}
        <Group mt="md">
          <Button size="md" onClick={save} loading={isLoading} disabled={!draft.trim()} variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>
            Save to Brain
          </Button>
          {draft && <Button variant="subtle" color="gray" onClick={() => dispatch(setDraft({ key: promptKey, text: '' }))}>Clear</Button>}
        </Group>
      </Card>
    </Stack>
  );
}

function Saved({ result }: { result: IngestResult }) {
  return (
    <motion.div initial={{ opacity: 0, scale: 0.97 }} animate={{ opacity: 1, scale: 1 }} transition={{ type: 'spring', stiffness: 220, damping: 20 }}>
      <Paper withBorder p="xl" radius="lg" className="glass saved-card">
        <Group>
          <ThemeIcon size={48} radius="xl" color="teal" variant="light"><IconCheck size={28} /></ThemeIcon>
          <div>
            <Title order={2}>Saved to your brain</Title>
            {result.path && <Anchor component={Link} to={noteHref(result.path)} size="sm">{result.path}</Anchor>}
          </div>
        </Group>
        <List mt="md" size="sm" spacing={4}>{(result.messages ?? []).map((m) => <List.Item key={m}>{m}</List.Item>)}</List>
        <Alert mt="lg" variant="light" color="indigo" title="Feynman step: this is what makes it stick">
          Close the note and explain the core idea in 5 sentences on the Tutor page. Only a graded teach-back raises mastery above L1.
        </Alert>
        <Group mt="lg">
          <Button component={Link} to="/tutor" variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>Teach it back</Button>
          {result.path && <Button component={Link} to={noteHref(result.path)} variant="default">Open note</Button>}
          <Button component={Link} to="/graph" variant="default">See graph</Button>
          <Button component={Link} to="/" variant="subtle">Today</Button>
          <Badge variant="light" color="gray" ml="auto">{result.type}</Badge>
        </Group>
      </Paper>
    </motion.div>
  );
}

export function CopyInline({ value }: { value: string }) {
  return (
    <CopyButton value={value}>
      {({ copied, copy }) => <Button size="xs" variant="subtle" onClick={copy}>{copied ? 'Copied' : 'Copy'}</Button>}
    </CopyButton>
  );
}
