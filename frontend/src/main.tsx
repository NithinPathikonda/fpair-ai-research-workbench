import '@mantine/core/styles.css';
import '@mantine/notifications/styles.css';
import '@mantine/spotlight/styles.css';
import './styles.css';

import { createTheme, MantineProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { Provider } from 'react-redux';
import { createBrowserRouter, RouterProvider } from 'react-router-dom';
import { Layout } from './components/Layout';
import Today from './pages/Today';
import { store } from './store';

// Everything except Today is loaded on demand, so the heavy bits (vis-network for Graph, KaTeX for notes)
// only download when you open those pages.
const lazyPage = (load: () => Promise<{ default: unknown }>) => ({ lazy: async () => ({ Component: (await load()).default as never }) });
const lazyNamed = (load: () => Promise<Record<string, unknown>>, name: string) => ({ lazy: async () => ({ Component: (await load())[name] as never }) });

const theme = createTheme({
  primaryColor: 'indigo',
  defaultRadius: 'md',
  fontFamily: 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  fontFamilyMonospace: '"JetBrains Mono", ui-monospace, Menlo, monospace',
  headings: { fontWeight: '750' },
  cursorType: 'pointer',
  colors: {
    dark: ['#c9d1e0', '#a5b0c5', '#7d8aa3', '#5b6780', '#3a4458', '#252d3f', '#1a2133', '#121826', '#0d121d', '#090d16'],
  },
});

const router = createBrowserRouter([
  {
    path: '/',
    element: <Layout />,
    children: [
      { index: true, element: <Today /> },
      { path: 'paper', ...lazyPage(() => import('./pages/Paper')) },
      { path: 'prompt/:kind', ...lazyPage(() => import('./pages/Prompt')) },
      { path: 'ask', ...lazyPage(() => import('./pages/Ask')) },
      { path: 'tutor', ...lazyPage(() => import('./pages/Tutor')) },
      { path: 'roadmap', ...lazyPage(() => import('./pages/Roadmap')) },
      { path: 'trends', ...lazyPage(() => import('./pages/Trends')) },
      { path: 'synth', ...lazyPage(() => import('./pages/Synth')) },
      { path: 'ideas', ...lazyNamed(() => import('./pages/Misc'), 'Ideas') },
      { path: 'search', ...lazyNamed(() => import('./pages/Misc'), 'Search') },
      { path: 'note', ...lazyNamed(() => import('./pages/Misc'), 'NotePage') },
      { path: 'graph', ...lazyPage(() => import('./pages/Graph')) },
      { path: 'guide', ...lazyNamed(() => import('./pages/Misc'), 'Guide') },
    ],
  },
], { basename: '/app' });

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Provider store={store}>
      <MantineProvider theme={theme} defaultColorScheme="dark">
        <Notifications position="bottom-right" limit={4} />
        <RouterProvider router={router} />
      </MantineProvider>
    </Provider>
  </StrictMode>,
);
