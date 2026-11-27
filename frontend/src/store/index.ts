import { configureStore } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import { useDispatch, useSelector } from 'react-redux';
import { brainApi } from './api';
import ui, { initialUi, type UiState } from './ui';

const KEY = 'research-brain-ui-v1';

function load(): UiState {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? { ...initialUi, ...JSON.parse(raw) } : initialUi;
  } catch {
    return initialUi;
  }
}

export const store = configureStore({
  reducer: { ui, [brainApi.reducerPath]: brainApi.reducer },
  preloadedState: { ui: load() },
  middleware: (gdm) => gdm().concat(brainApi.middleware),
});

// persist the ui slice (throttled); server data is never persisted, the API is the source of truth
let t: ReturnType<typeof setTimeout> | undefined;
let last: UiState | undefined;
store.subscribe(() => {
  const s = store.getState().ui;
  if (s === last) return;
  last = s;
  clearTimeout(t);
  t = setTimeout(() => {
    try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* quota or private mode */ }
  }, 300);
});

// refetch on window focus: switching back from Gemini shows fresh data
setupListeners(store.dispatch);

export type RootState = ReturnType<typeof store.getState>;
export type AppDispatch = typeof store.dispatch;
export const useAppDispatch = useDispatch.withTypes<AppDispatch>();
export const useAppSelector = useSelector.withTypes<RootState>();
