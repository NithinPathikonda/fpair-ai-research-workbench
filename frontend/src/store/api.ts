// RTK Query: every server call, cached and tagged. Mutations invalidate exactly the views they change,
// and the high-frequency ones (skip a paper, grade a card, set a level) update the cache optimistically
// so the UI reacts instantly and rolls back if the server says no.
import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';
import type {
  FetchState, Idea, IngestResult, Note, PaperDetail, PromptResult, Roadmap, SearchResult,
  SynthData, Today, Trends, TutorData,
} from '../types';

export const brainApi = createApi({
  reducerPath: 'brainApi',
  baseQuery: fetchBaseQuery({ baseUrl: '/api/v1' }),
  tagTypes: ['Today', 'Paper', 'Tutor', 'Roadmap', 'Ideas', 'Synth', 'Lessons', 'Meta'],
  endpoints: (b) => ({
    today: b.query<Today, void>({ query: () => 'today', providesTags: ['Today'] }),
    meta: b.query<{ due_count: number; fetching: boolean }, void>({ query: () => 'meta', providesTags: ['Meta'] }),
    fetchStatus: b.query<FetchState, void>({ query: () => 'fetch' }),
    startFetch: b.mutation<FetchState, void>({ query: () => ({ url: 'fetch', method: 'POST' }) }),
    addPaper: b.mutation<{ id: string }, string>({
      query: (ref) => ({ url: 'add', method: 'POST', body: { ref } }),
      invalidatesTags: ['Today', 'Synth'],
    }),

    setStatus: b.mutation<{ ok: boolean }, { id: string; status: string }>({
      query: (body) => ({ url: 'status', method: 'POST', body }),
      async onQueryStarted({ id, status }, { dispatch, queryFulfilled }) {
        // optimistic: drop the card from Today right away (or keep it when restoring with Undo)
        const patch = status === 'new' ? null : dispatch(brainApi.util.updateQueryData('today', undefined, (d) => {
          d.top = d.top.filter((p) => p.id !== id);
          d.skim = d.skim.filter((p) => p.id !== id);
        }));
        try { await queryFulfilled; } catch { patch?.undo(); }
      },
      invalidatesTags: (_r, _e, { status }) => (status === 'new' ? ['Today'] : []),
    }),

    paper: b.query<PaperDetail, string>({ query: (id) => ({ url: 'paper', params: { id } }), providesTags: (_r, _e, id) => [{ type: 'Paper', id }] }),

    promptDeep: b.query<PromptResult, string>({ query: (id) => ({ url: 'prompt/deep', params: { id } }) }),
    promptQuiz: b.query<PromptResult, string>({ query: (id) => ({ url: 'prompt/quiz', params: { id } }) }),
    promptLearn: b.query<PromptResult, string>({ query: (slug) => ({ url: 'prompt/learn', params: { slug } }) }),
    promptSynth: b.mutation<PromptResult, { ids: string[]; title: string }>({ query: (body) => ({ url: 'prompt/synth', method: 'POST', body }) }),
    promptAsk: b.mutation<PromptResult, { question: string; topic: string; paper: string }>({ query: (body) => ({ url: 'prompt/ask', method: 'POST', body }) }),
    promptGrade: b.mutation<PromptResult, { concept: string; teachback: string }>({ query: (body) => ({ url: 'prompt/grade', method: 'POST', body }) }),
    promptTrends: b.mutation<PromptResult, { q: string; source: string; days: number }>({ query: (body) => ({ url: 'prompt/trends', method: 'POST', body }) }),

    ingest: b.mutation<IngestResult, string>({
      query: (answer) => ({ url: 'ingest', method: 'POST', body: { answer }, validateStatus: (r) => r.status === 200 || r.status === 422 }),
      // a saved answer can touch notes, mastery, reviews, ideas and the graph
      invalidatesTags: (r) => (r?.ok ? ['Today', 'Paper', 'Tutor', 'Roadmap', 'Ideas', 'Synth', 'Lessons', 'Meta'] : []),
    }),

    tutor: b.query<TutorData, void>({ query: () => 'tutor', providesTags: ['Tutor'] }),
    review: b.mutation<{ ok: boolean; due: number }, { question: string; grade: string }>({
      query: (body) => ({ url: 'review', method: 'POST', body }),
      async onQueryStarted({ question }, { dispatch, queryFulfilled }) {
        const patch = dispatch(brainApi.util.updateQueryData('tutor', undefined, (d) => {
          d.due_now = d.due_now.filter((r) => r.question !== question);
        }));
        try { await queryFulfilled; } catch { patch.undo(); }
      },
      invalidatesTags: ['Meta', 'Today'],
    }),

    roadmap: b.query<Roadmap, void>({ query: () => 'roadmap', providesTags: ['Roadmap'] }),
    setLevel: b.mutation<{ ok: boolean }, { concept: string; level: number }>({
      query: (body) => ({ url: 'roadmap/level', method: 'POST', body }),
      async onQueryStarted({ concept, level }, { dispatch, queryFulfilled }) {
        const patch = dispatch(brainApi.util.updateQueryData('roadmap', undefined, (d) => {
          d.stages.forEach((s) => s.nodes.forEach((n) => { if (n.concept === concept) n.level = level; }));
        }));
        try { await queryFulfilled; } catch { patch.undo(); }
      },
      invalidatesTags: ['Roadmap', 'Tutor', 'Today'],
    }),

    trends: b.query<Trends, { q: string; source: string; days: number }>({ query: (params) => ({ url: 'trends', params }) }),
    synth: b.query<SynthData, void>({ query: () => 'synth', providesTags: ['Synth'] }),
    ideas: b.query<Idea[], void>({ query: () => 'ideas', providesTags: ['Ideas'] }),
    lessons: b.query<{ path: string; title: string }[], void>({ query: () => 'lessons', providesTags: ['Lessons'] }),
    note: b.query<Note, string>({ query: (path) => ({ url: 'note', params: { path } }) }),
    search: b.query<SearchResult, string>({ query: (q) => ({ url: 'search', params: { q } }) }),
  }),
});

export const {
  useTodayQuery, useMetaQuery, useFetchStatusQuery, useStartFetchMutation, useAddPaperMutation, useSetStatusMutation,
  usePaperQuery, usePromptDeepQuery, usePromptQuizQuery, usePromptLearnQuery, usePromptSynthMutation,
  usePromptAskMutation, usePromptGradeMutation, usePromptTrendsMutation, useIngestMutation, useTutorQuery,
  useReviewMutation, useRoadmapQuery, useSetLevelMutation, useTrendsQuery, useSynthQuery, useIdeasQuery,
  useLessonsQuery, useNoteQuery, useSearchQuery, useLazySearchQuery,
} = brainApi;
