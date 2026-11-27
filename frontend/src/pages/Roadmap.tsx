import {
  Accordion, Anchor, Badge, Button, Card, Group, Progress, SegmentedControl, SimpleGrid, Skeleton, Stack, Text, Tooltip,
} from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconBook2, IconBrandYoutube, IconLock, IconSparkles, IconTrendingUp } from '@tabler/icons-react';
import { motion } from 'motion/react';
import { Link } from 'react-router-dom';
import { PageHead, PctStat, StatCard } from '../components/Cards';
import { LEVEL_COLORS, LEVELS } from '../lib';
import { useRoadmapQuery, useSetLevelMutation } from '../store/api';
import type { RoadmapNode } from '../types';

export default function Roadmap() {
  const { data } = useRoadmapQuery();
  if (!data) return <Stack><Skeleton h={40} w="50%" /><Skeleton h={400} radius="lg" /></Stack>;
  const firstOpen = data.stages.find((s) => s.pct < 100)?.id ?? data.stages[0]?.id;
  return (
    <>
      <PageHead title="Beginner → top 1% roadmap" sub="The building blocks that make any paper's math and ablations readable. Each concept has a video, a visual blog, and a $0 first-principles lesson."
        right={<Button component={Link} to="/tutor" variant="default">Teach-back grading</Button>} />
      <SimpleGrid cols={{ base: 2, md: 4 }} mb="lg">
        <PctStat label="Overall mastery" value={data.overall_pct} icon={<IconSparkles size={20} />} />
        <StatCard label="Mastered" value={data.mastered} icon={<IconBook2 size={20} />} sub={`of ${data.total} at target depth`} />
        <StatCard label="In progress" value={data.started} icon={<IconTrendingUp size={20} />} sub="concepts at L1+" />
        <Card withBorder className="glass">
          <Text size="xs" tt="uppercase" fw={700} c="dimmed">Levels</Text>
          <Stack gap={2} mt={6}>
            {LEVELS.map((l, i) => <Text key={l} size="xs"><Badge size="xs" color={LEVEL_COLORS[i]} variant="light" mr={6}>L{i}</Badge>{l}</Text>)}
          </Stack>
        </Card>
      </SimpleGrid>

      <Accordion multiple defaultValue={[firstOpen]} variant="separated" radius="lg" chevronPosition="right">
        {data.stages.map((s) => (
          <Accordion.Item key={s.id} value={s.id} className="glass">
            <Accordion.Control>
              <Group justify="space-between" wrap="nowrap" pr="md">
                <div>
                  <Text fw={700}>{s.title}</Text>
                  <Text size="xs" c="dimmed">{s.subtitle}</Text>
                </div>
                <Stack gap={4} w={130} align="flex-end">
                  <Text size="xs" fw={700}>{s.pct}%</Text>
                  <Progress value={s.pct} w="100%" size="sm" radius="xl" />
                </Stack>
              </Group>
            </Accordion.Control>
            <Accordion.Panel>
              <Text size="sm" mb="md"><b>Milestone:</b> {s.goal}</Text>
              <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }}>
                {s.nodes.map((n, i) => <NodeCard key={n.slug} n={n} i={i} />)}
              </SimpleGrid>
            </Accordion.Panel>
          </Accordion.Item>
        ))}
      </Accordion>
    </>
  );
}

function NodeCard({ n, i }: { n: RoadmapNode; i: number }) {
  const [setLevel] = useSetLevelMutation();
  const status = {
    mastered: <Badge color="teal" variant="light" miw="max-content">L{n.level} mastered</Badge>,
    learning: <Badge variant="light" miw="max-content">L{n.level} / L{n.target_level}</Badge>,
    ready: <Badge color="orange" variant="light" miw="max-content">ready</Badge>,
    locked: <Tooltip label={`Learn first: ${n.prereq_missing.join(', ') || n.prereqs.join(', ')}`}><Badge color="gray" variant="light" miw="max-content" leftSection={<IconLock size={11} />}>locked</Badge></Tooltip>,
  }[n.status];
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }} style={{ height: '100%' }}>
      <Card withBorder padding="md" className="glass lift" h="100%">
        <Group justify="space-between" align="flex-start" wrap="nowrap">
          <Text fw={650} size="sm">{n.concept}</Text>{status}
        </Group>
        <Progress value={n.level * 25} mt="sm" mb="sm" size="xs" radius="xl" color={LEVEL_COLORS[n.level]} />
        <Text size="xs"><b>Why for papers:</b> {n.why_papers}</Text>
        <Text size="xs" c="dimmed" mt={6}><b>Intuition:</b> {n.intuition}</Text>
        <Stack gap={4} mt="sm">
          {n.video && <Tooltip label={`${n.video.title} · ${n.video.channel}`} openDelay={300}><Anchor href={n.video.url} target="_blank" size="xs" className="res-link"><IconBrandYoutube size={15} color="#ef4444" style={{ flex: 'none' }} /><Text size="xs" lineClamp={1} style={{ flex: 1 }}>{n.video.title}</Text><Text size="10px" c="dimmed" style={{ flex: 'none' }}>{n.video.channel}</Text></Anchor></Tooltip>}
          {n.blog && <Tooltip label={`${n.blog.title} · ${n.blog.author}`} openDelay={300}><Anchor href={n.blog.url} target="_blank" size="xs" className="res-link"><IconBook2 size={15} style={{ flex: 'none' }} /><Text size="xs" lineClamp={1} style={{ flex: 1 }}>{n.blog.title}</Text><Text size="10px" c="dimmed" style={{ flex: 'none' }}>{n.blog.author}</Text></Anchor></Tooltip>}
        </Stack>
        <Group mt="md" gap={6} style={{ marginTop: 'auto', paddingTop: 12 }}>
          <Button size="xs" component={Link} to={`/prompt/learn?slug=${n.slug}`} variant="gradient" gradient={{ from: 'indigo', to: 'cyan' }}>Learn</Button>
          <Button size="xs" component={Link} to={`/trends?q=${encodeURIComponent(n.search_query)}`} variant="default">Papers</Button>
        </Group>
        <Tooltip label="Your honest level. Only claim L3+ if you derived or coded it." withArrow>
          <SegmentedControl mt="sm" size="xs" fullWidth value={String(n.level)} data={['0', '1', '2', '3', '4'].map((v) => ({ value: v, label: `L${v}` }))}
            onChange={(v) => { setLevel({ concept: n.concept, level: Number(v) }); notifications.show({ message: `${n.concept} → L${v} (${LEVELS[Number(v)]})`, color: LEVEL_COLORS[Number(v)] }); }} />
        </Tooltip>
      </Card>
    </motion.div>
  );
}
