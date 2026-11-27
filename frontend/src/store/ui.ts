// Client-only state that must survive navigation and reloads (persisted to localStorage):
//  - drafts:   the Gemini answer you pasted but haven't saved yet, per prompt
//  - session:  the last POST-built prompt (ask / synth / grade / trends), so /prompt/session survives refresh
//  - progress: which step of the copy → Gemini → save flow you reached, per prompt
//  - recent:   recently opened papers, offered first in the ⌘K palette
import { createSlice, type PayloadAction } from '@reduxjs/toolkit';
import type { PromptResult } from '../types';

export interface UiState {
  drafts: Record<string, string>;
  session: PromptResult | null;
  progress: Record<string, number>;
  recent: { id: string; title: string }[];
}

export const initialUi: UiState = { drafts: {}, session: null, progress: {}, recent: [] };

const ui = createSlice({
  name: 'ui',
  initialState: initialUi,
  reducers: {
    setDraft(s, a: PayloadAction<{ key: string; text: string }>) {
      if (a.payload.text) s.drafts[a.payload.key] = a.payload.text;
      else delete s.drafts[a.payload.key];
    },
    setSession(s, a: PayloadAction<PromptResult>) {
      s.session = a.payload;
    },
    setProgress(s, a: PayloadAction<{ key: string; step: number }>) {
      s.progress[a.payload.key] = Math.max(s.progress[a.payload.key] ?? 0, a.payload.step);
    },
    resetPrompt(s, a: PayloadAction<string>) {
      delete s.drafts[a.payload];
      delete s.progress[a.payload];
    },
    visitPaper(s, a: PayloadAction<{ id: string; title: string }>) {
      s.recent = [a.payload, ...s.recent.filter((r) => r.id !== a.payload.id)].slice(0, 8);
    },
  },
});

export const { setDraft, setSession, setProgress, resetPrompt, visitPaper } = ui.actions;
export default ui.reducer;
