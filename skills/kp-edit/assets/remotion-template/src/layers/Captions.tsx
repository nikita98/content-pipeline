// Word-by-word captions from audio/captions.json (@remotion/captions),
// the spoken word in the highlight color, inside the safe zone.
// A storyboard scene with "captions": false hides them for its time range.
import React, {useMemo} from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {createTikTokStyleCaptions} from '@remotion/captions';
import type {Caption} from '@remotion/captions';
import {useVideo} from '../lib/context';
import {SAFE, SAFE_BOX} from '../lib/kit';

export const CaptionsLayer: React.FC = () => {
  const {data, fonts, c} = useVideo();
  const frame = useCurrentFrame(); // relative to voice.wav
  const k = data.kit.captions;

  const pages = useMemo(
    () =>
      createTikTokStyleCaptions({
        // A new page after the end of a sentence.
        captions: (data.captions as Caption[]).map((cap) =>
          /[.!?…]["»”)]*$/.test(cap.text.trim()) ? {...cap, pageBreakAfter: true} : cap,
        ),
        combineTokensWithinMilliseconds: k.combine_ms ?? 800,
        breakOnSilenceAfterMilliseconds: 500,
      }).pages,
    [data.captions, k.combine_ms],
  );

  if (k.enabled === false) return null;
  const t = (frame / data.fps) * 1000;
  const sec = t / 1000;
  const hidden = data.storyboard.scenes.some((s) => s.captions === false && sec >= s.start && sec < s.end);
  if (hidden) return null;

  const page = pages.find((p) => t >= p.startMs && t < p.startMs + p.durationMs);
  if (!page || page.tokens.length === 0) return null;
  const last = page.tokens[page.tokens.length - 1];
  if (t > last.toMs + (k.hold_ms ?? 600)) return null;
  let activeIndex = -1;
  page.tokens.forEach((tok, i) => {
    if (t >= tok.fromMs) activeIndex = i;
  });

  // Shrink long pages so they stay within the 830 px safe width.
  const chars = page.text.length;
  const base = k.size ?? 84;
  const size = Math.round(base * Math.max(0.6, Math.min(1, 22 / Math.max(chars, 1))));

  return (
    <AbsoluteFill style={{pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          left: SAFE.left,
          width: SAFE_BOX.width,
          bottom: SAFE.bottom + (k.bottom_px ?? 40),
          display: 'flex',
          justifyContent: 'center',
          textAlign: 'center',
        }}
      >
        <div
          style={{
            fontFamily: fonts[k.font ?? 'display'],
            fontWeight: k.weight ?? 700,
            fontSize: size,
            lineHeight: 1.12,
            textTransform: k.uppercase ? 'uppercase' : 'none',
            color: c(k.color, 'light'),
            WebkitTextStroke: `${k.stroke_px ?? 10}px ${c(k.stroke, 'bg')}`,
            paintOrder: 'stroke fill',
            whiteSpace: 'pre-wrap',
            overflowWrap: 'break-word',
            maxWidth: SAFE_BOX.width,
          }}
        >
          {page.tokens.map((tok, i) => {
            // The current word stays highlighted until the next one starts.
            const active = i === activeIndex;
            return (
              <span key={`${tok.fromMs}-${i}`} style={{color: active ? c(k.highlight, 'accent') : undefined}}>
                {tok.text}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
