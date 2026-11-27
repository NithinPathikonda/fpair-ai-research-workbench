import { Anchor, Badge, Button, Card, Group, Text, ThemeIcon, Tooltip } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconBrandGithub, IconExternalLink, IconEyeCheck, IconPlayerSkipForward, IconSparkles } from '@tabler/icons-react';
import { motion } from 'motion/react';
import { useEffect, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { paperHref } from '../lib';
import { useSetStatusMutation } from '../store/api';
import type { Paper } from '../types';

export function StatCard(props: { label: string; value: number; sub?: ReactNode; icon: ReactNode }) {
  return <StatCardInner {...props} />;
}

function StatCardInner({ label, value, sub, icon, suffix = '' }: { label: string; value: number; sub?: ReactNode; icon: ReactNode; suffix?: string }) {
  const n = useCountUp(value);
  return (
    <Card withBorder padding="lg" className="glass lift">
      <Group justify="space-between" align="flex-start" wrap="nowrap">
        <div style={{ minWidth: 0 }}>
          <Text size="xs" tt="uppercase" fw={700} c="dimmed" lts={0.6} truncate title={label}>{label}</Text>
          <Text fz={30} fw={800} className="gradient-text" lh={1.2} mt={4}>{n}{suffix}</Text>
        </div>
        <ThemeIcon size={38} radius="md" variant="light" style={{ flex: 'none' }}>{icon}</ThemeIcon>
      </Group>
      {sub && <Text size="xs" c="dimmed" mt={4}>{sub}</Text>}
    </Card>
  );
}

export function PctStat(props: { label: string; value: number; sub?: ReactNode; icon: ReactNode }) {
  return <StatCardInner {...props} suffix="%" />;
}

function useCountUp(end: number, ms = 700) {
  const [v, setV] = useState(0);
  useEffect(() => {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { setV(end); return; }
    const t0 = performance.now();
    let raf = 0;
    const tick = (t: number) => {
      const k = Math.min(1, (t - t0) / ms);
      setV(Math.round(end * (1 - Math.pow(1 - k, 3))));
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    const safety = setTimeout(() => setV(end), ms + 400); // rAF can stall in hidden panels
    return () => { cancelAnimationFrame(raf); clearTimeout(safety); };
  }, [end, ms]);
  return v;
}

export function PaperCard({ p, compact = false, index = 0 }: { p: Paper; compact?: boolean; index?: number }) {
  const [setStatus] = useSetStatusMutation();

  const mark = (status: 'skim' | 'skip') => {
    setStatus({ id: p.id, status });
    notifications.show({
      id: `undo-${p.id}`,
      title: status === 'skip' ? 'Skipped' : 'Marked as skimmed',
      message: (
        <Group justify="space-between" gap="xs" wrap="nowrap">
          <Text size="sm" lineClamp={1}>{p.title}</Text>
          <Button size="compact-xs" variant="light" onClick={() => { setStatus({ id: p.id, status: 'new' }); notifications.hide(`undo-${p.id}`); }}>
            Undo
          </Button>
        </Group>
      ),
      autoClose: 5000,
    });
  };

  return (
    <motion.div layout initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, x: 40, scale: 0.96, transition: { duration: 0.22 } }}
      transition={{ delay: Math.min(index, 10) * 0.035, type: 'spring', stiffness: 260, damping: 26 }}
      style={{ height: '100%' }}>
      <Card withBorder padding="lg" className="glass lift paper-card" h="100%">
        <Group align="flex-start" wrap="nowrap" gap="sm">
          <Tooltip label={p.reasons || 'ranking score'} multiline w={280} withArrow>
            <Badge size="lg" radius="sm" variant="light" className="score">{p.score.toFixed(2)}</Badge>
          </Tooltip>
          <div style={{ minWidth: 0, flex: 1 }}>
            <Anchor component={Link} to={paperHref(p.id)} fw={650} fz={compact ? 'sm' : 'md'} lh={1.35} c="var(--mantine-color-text)" className="paper-title">
              {p.title}
            </Anchor>
            <Group gap={6} mt={6}>
              <Badge size="xs" variant="default">{p.source}</Badge>
              {p.published && <Badge size="xs" variant="default">{p.published}</Badge>}
              {p.hf_upvotes > 0 && <Badge size="xs" color="orange" variant="light">{p.hf_upvotes} HF</Badge>}
              {p.citations > 0 && <Badge size="xs" color="teal" variant="light">{p.citations} cites</Badge>}
              {p.code_repo && <Badge size="xs" color="indigo" variant="light">code</Badge>}
              {p.note_path && <Badge size="xs" color="teal" variant="filled">studied</Badge>}
            </Group>
          </div>
        </Group>
        {!compact && (
          <>
            {p.reasons && <Text size="xs" c="dimmed" mt="sm" className="why">Why: {p.reasons}</Text>}
            <Text size="sm" mt="sm" lineClamp={4}>{p.abstract}</Text>
          </>
        )}
        <Group gap={6} mt="md" pt={compact ? 0 : 'xs'} style={{ marginTop: 'auto' }}>
          <Button size="xs" component={Link} to={`/prompt/deep?id=${encodeURIComponent(p.id)}`} leftSection={<IconSparkles size={14} />}
            variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>
            Deep-dive
          </Button>
          {!compact && p.url && <Button size="xs" variant="default" component="a" href={p.url} target="_blank" leftSection={<IconExternalLink size={13} />}>Source</Button>}
          {!compact && p.code_repo && <Button size="xs" variant="default" component="a" href={p.code_repo} target="_blank" leftSection={<IconBrandGithub size={13} />}>Code</Button>}
          <Group gap={4} ml="auto">
            <Tooltip label="Skimmed"><Button size="xs" variant="subtle" color="gray" onClick={() => mark('skim')} px={8}><IconEyeCheck size={16} /></Button></Tooltip>
            <Tooltip label="Skip"><Button size="xs" variant="subtle" color="gray" onClick={() => mark('skip')} px={8}><IconPlayerSkipForward size={16} /></Button></Tooltip>
          </Group>
        </Group>
      </Card>
    </motion.div>
  );
}

export function PageHead({ title, sub, right }: { title: string; sub?: ReactNode; right?: ReactNode }) {
  return (
    <Group justify="space-between" align="flex-start" mb="lg" wrap="wrap" gap="md">
      <div style={{ flex: 1, minWidth: 260 }}>
        <Text component="h1" fz={{ base: 24, sm: 30 }} fw={800} lh={1.15} className="gradient-title" m={0}>{title}</Text>
        {sub && <Text c="dimmed" size="sm" mt={6}>{sub}</Text>}
      </div>
      {right && <Group gap="xs">{right}</Group>}
    </Group>
  );
}
