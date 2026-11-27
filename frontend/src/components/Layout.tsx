// App shell: sidebar nav (collapses to a burger in a narrow side-by-side pane), header with ⌘K Spotlight,
// theme toggle, live review badge, and g-then-key shortcuts.
import {
  ActionIcon, AppShell, Badge, Burger, Group, Kbd, NavLink, Progress, ScrollArea, Text, Tooltip, UnstyledButton,
  useComputedColorScheme, useMantineColorScheme,
} from '@mantine/core';
import { useDebouncedValue, useDisclosure, useHotkeys } from '@mantine/hooks';
import { Spotlight, spotlight } from '@mantine/spotlight';
import {
  IconBook, IconBrain, IconBulb, IconChartDots3, IconHelpCircle, IconHome, IconMessageQuestion, IconMoon,
  IconRoute, IconSearch, IconSparkles, IconSun, IconTrendingUp, IconFileText, IconRefresh,
} from '@tabler/icons-react';
import { useState, type ReactNode } from 'react';
import { Link, Outlet, useLocation, useNavigate, useNavigation } from 'react-router-dom';
import { noteHref, paperHref } from '../lib';
import { useMetaQuery, useSearchQuery, useStartFetchMutation } from '../store/api';
import { useAppSelector } from '../store';

const NAV = [
  { to: '/', label: 'Today', icon: IconHome, key: 't' },
  { to: '/ask', label: 'Ask', icon: IconMessageQuestion, key: 'a' },
  { to: '/tutor', label: 'Tutor', icon: IconBrain, key: 'u' },
  { to: '/roadmap', label: 'Roadmap', icon: IconRoute, key: 'r' },
  { to: '/trends', label: 'Trends', icon: IconTrendingUp, key: 'n' },
  { to: '/synth', label: 'Synthesize', icon: IconSparkles, key: 's' },
  { to: '/ideas', label: 'Ideas', icon: IconBulb, key: 'i' },
  { to: '/graph', label: 'Graph', icon: IconChartDots3, key: 'g' },
  { to: '/guide', label: 'Guide', icon: IconHelpCircle, key: '?' },
];

export function Layout() {
  const [opened, { toggle, close }] = useDisclosure();
  const loc = useLocation();
  const nav = useNavigate();
  const navigating = useNavigation().state !== 'idle';
  const { setColorScheme } = useMantineColorScheme();
  const scheme = useComputedColorScheme('dark');
  const { data: meta } = useMetaQuery(undefined, { pollingInterval: 60_000, refetchOnFocus: true });
  const [gAt, setGAt] = useState(0);

  useHotkeys([
    ['/', () => spotlight.open()],
    ['shift+/', () => nav('/guide')],
    ['g', () => setGAt(Date.now())],
    ...NAV.filter((n) => n.key !== '?').map((n) => [n.key, () => { if (Date.now() - gAt < 900) { setGAt(0); nav(n.to); } }] as [string, () => void]),
  ]);

  return (
    <AppShell header={{ height: 58 }} navbar={{ width: 216, breakpoint: 'sm', collapsed: { mobile: !opened } }} padding="lg">
      {navigating && <Progress value={100} animated size={2} radius={0} style={{ position: 'fixed', top: 0, left: 0, right: 0, zIndex: 400 }} />}
      <AppShell.Header className="glass-header">
        <Group h="100%" px="md" justify="space-between" wrap="nowrap">
          <Group gap="sm" wrap="nowrap">
            <Burger opened={opened} onClick={toggle} hiddenFrom="sm" size="sm" />
            <UnstyledButton component={Link} to="/" className="brand">
              <span className="brand-mark">FP</span>
              <Text fw={750} visibleFrom="xs">Research Brain</Text>
            </UnstyledButton>
          </Group>
          <Group gap="xs" wrap="nowrap">
            <UnstyledButton className="cmdk" onClick={() => spotlight.open()}>
              <IconSearch size={15} />
              <Text size="sm" c="dimmed" visibleFrom="sm">Search or jump…</Text>
              <Kbd size="xs" visibleFrom="sm">⌘K</Kbd>
            </UnstyledButton>
            <Tooltip label={scheme === 'dark' ? 'Light mode' : 'Dark mode'}>
              <ActionIcon variant="default" size="lg" radius="md" onClick={() => setColorScheme(scheme === 'dark' ? 'light' : 'dark')} aria-label="Toggle color scheme">
                {scheme === 'dark' ? <IconSun size={17} /> : <IconMoon size={17} />}
              </ActionIcon>
            </Tooltip>
          </Group>
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="sm" className="glass-nav">
        <AppShell.Section grow component={ScrollArea}>
          {NAV.map((n) => (
            <NavLink key={n.to} component={Link} to={n.to} label={n.label} onClick={close}
              active={n.to === '/' ? loc.pathname === '/' : loc.pathname.startsWith(n.to)}
              leftSection={<n.icon size={18} stroke={1.7} />}
              rightSection={n.to === '/tutor' && meta?.due_count ? <Badge size="sm" circle variant="filled">{meta.due_count}</Badge> : null}
              variant="light" className="nav-item" />
          ))}
        </AppShell.Section>
        <AppShell.Section>
          <Text size="xs" c="dimmed" px="sm" pb={6} lh={2}>
            <Kbd size="xs">⌘K</Kbd> search<br /><Kbd size="xs">g</Kbd> + key: jump
          </Text>
          <NavLink href="/" label="Classic UI" leftSection={<IconBook size={16} />} c="dimmed" />
        </AppShell.Section>
      </AppShell.Navbar>

      <AppShell.Main>
        <div className="aurora" />
        <div className="page-wrap">
          <Outlet />
        </div>
      </AppShell.Main>

      <Palette />
    </AppShell>
  );
}

/** ⌘K Spotlight: pages, actions, recent papers, and live search over papers + your notes. */
function Palette() {
  const nav = useNavigate();
  const [query, setQuery] = useState('');
  const [q] = useDebouncedValue(query.trim(), 150);
  const { data, isFetching } = useSearchQuery(q, { skip: q.length < 2 });
  const recent = useAppSelector((s) => s.ui.recent);
  const [startFetch] = useStartFetchMutation();
  const { setColorScheme } = useMantineColorScheme();
  const scheme = useComputedColorScheme('dark');
  const ql = query.toLowerCase();

  const item = (key: string, label: ReactNode, icon: ReactNode, onClick: () => void, right?: ReactNode) => (
    <Spotlight.Action key={key} onClick={onClick} leftSection={icon} rightSection={right}>
      <Text size="sm" lineClamp={1} style={{ flex: 1, textAlign: 'left' }}>{label}</Text>
    </Spotlight.Action>
  );

  const pages = NAV.filter((n) => !ql || n.label.toLowerCase().includes(ql));
  const showRecent = !q && recent.length > 0;

  return (
    <Spotlight.Root query={query} onQueryChange={setQuery} shortcut={['mod + K']} scrollable maxHeight={480}
      overlayProps={{ backgroundOpacity: 0.45, blur: 3 }} radius="lg">
      <Spotlight.Search placeholder="Search papers, notes, pages… or type a question" leftSection={<IconSearch size={18} />} />
      <Spotlight.ActionsList>
        {pages.length > 0 && (
          <Spotlight.ActionsGroup label="Go to">
            {pages.map((n) => item(n.to, n.label, <n.icon size={18} />, () => nav(n.to), n.key !== '?' ? <Kbd size="xs">g {n.key}</Kbd> : <Kbd size="xs">?</Kbd>))}
          </Spotlight.ActionsGroup>
        )}
        {showRecent && (
          <Spotlight.ActionsGroup label="Recently opened">
            {recent.map((r) => item(`r-${r.id}`, r.title, <IconFileText size={18} />, () => nav(paperHref(r.id))))}
          </Spotlight.ActionsGroup>
        )}
        {q.length >= 2 && data && data.notes.length > 0 && (
          <Spotlight.ActionsGroup label="Your notes">
            {data.notes.slice(0, 5).map((n) => item(`n-${n.path}`, n.title, <IconBook size={18} />, () => nav(noteHref(n.path)), <Badge size="xs" color="teal" variant="light">note</Badge>))}
          </Spotlight.ActionsGroup>
        )}
        {q.length >= 2 && data && data.papers.length > 0 && (
          <Spotlight.ActionsGroup label="Papers">
            {data.papers.slice(0, 8).map((p) => item(`p-${p.id}`, p.title, <IconFileText size={18} />, () => nav(paperHref(p.id)),
              <Badge size="xs" variant={p.note_path ? 'light' : 'default'} color={p.note_path ? 'teal' : 'gray'}>{p.note_path ? 'studied' : p.source}</Badge>))}
          </Spotlight.ActionsGroup>
        )}
        {q.length >= 2 && (
          <Spotlight.ActionsGroup label="Do with this text">
            {item('ask', <>Ask the tutor: “{q}”</>, <IconMessageQuestion size={18} />, () => nav(`/ask?question=${encodeURIComponent(q)}`))}
            {item('trend', <>Explore trends: {q}</>, <IconTrendingUp size={18} />, () => nav(`/trends?q=${encodeURIComponent(q)}`))}
            {item('search', <>Full search: {q}</>, <IconSearch size={18} />, () => nav(`/search?q=${encodeURIComponent(q)}`))}
          </Spotlight.ActionsGroup>
        )}
        {!q && (
          <Spotlight.ActionsGroup label="Actions">
            {item('fetch', 'Fetch latest papers', <IconRefresh size={18} />, () => { startFetch(); nav('/'); })}
            {item('theme', `Switch to ${scheme === 'dark' ? 'light' : 'dark'} mode`, scheme === 'dark' ? <IconSun size={18} /> : <IconMoon size={18} />,
              () => setColorScheme(scheme === 'dark' ? 'light' : 'dark'))}
          </Spotlight.ActionsGroup>
        )}
        {q.length >= 2 && isFetching && !data && <Spotlight.Empty>Searching…</Spotlight.Empty>}
      </Spotlight.ActionsList>
    </Spotlight.Root>
  );
}
