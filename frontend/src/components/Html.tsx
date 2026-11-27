// Renders server-made Markdown HTML safely (notes are pasted LLM output: sanitize before injecting),
// then typesets $...$ / $$...$$ math with KaTeX.
import DOMPurify from 'dompurify';
import renderMathInElement from 'katex/contrib/auto-render';
import 'katex/dist/katex.min.css';
import { useEffect, useMemo, useRef } from 'react';
import { Typography } from '@mantine/core';

export function Html({ html }: { html: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const clean = useMemo(() => DOMPurify.sanitize(html), [html]);
  useEffect(() => {
    if (!ref.current) return;
    renderMathInElement(ref.current, {
      delimiters: [
        { left: '$$', right: '$$', display: true },
        { left: '$', right: '$', display: false },
        { left: '\\(', right: '\\)', display: false },
        { left: '\\[', right: '\\]', display: true },
      ],
      throwOnError: false,
    });
  }, [clean]);
  return (
    <Typography className="note-body">
      <div ref={ref} dangerouslySetInnerHTML={{ __html: clean }} />
    </Typography>
  );
}
