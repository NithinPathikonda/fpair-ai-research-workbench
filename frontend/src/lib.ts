// Small shared helpers.

/** Copy that also works inside VS Code / Antigravity embedded browsers, where navigator.clipboard is often blocked. */
export async function copyText(text: string): Promise<boolean> {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch { /* fall through to legacy path */ }
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.setAttribute('readonly', '');
  ta.style.cssText = 'position:fixed;top:0;left:-9999px;opacity:0';
  document.body.appendChild(ta);
  ta.select();
  ta.setSelectionRange(0, text.length);
  let ok = false;
  try { ok = document.execCommand('copy'); } catch { ok = false; }
  ta.remove();
  return ok;
}

export function download(text: string, name: string) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

/** Does a pasted Gemini answer look like it kept its YAML header? (the server does the real validation) */
export function looksLikeAnswer(v: string): boolean {
  const t = v.trim();
  return /^---\s*$/m.test(t.slice(0, 600)) && /^type:\s*\w+/m.test(t);
}

export const fmt = (n: number) => n.toLocaleString();

export const LEVELS = ['unseen', 'recognize', 'explain', 'derive / code', 'critique & apply'];
export const LEVEL_COLORS = ['gray', 'red', 'orange', 'indigo', 'teal'];

export const paperHref = (id: string) => `/paper?id=${encodeURIComponent(id)}`;
export const noteHref = (path: string) => `/note?path=${encodeURIComponent(path)}`;
