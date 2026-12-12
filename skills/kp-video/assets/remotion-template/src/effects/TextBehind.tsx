// text-behind: a giant word behind the person, the head covers the bottom of the letters.
import React from 'react';
import {Easing} from 'remotion';
import {HEIGHT, SAFE, SAFE_BOX, WIDTH} from '../lib/kit';
import {capHeight, ease, num, str, width100} from './core';
import type {EffectDef, FxCtx} from './core';

const Word: React.FC<{c: FxCtx}> = ({c}) => {
  const {fonts, c: color} = c.video;
  const text = str(c, 'text').trim().toUpperCase();
  const kicker = str(c, 'kicker').trim();
  if (!text) throw new Error(`Scene ${c.scene.id}: effect text-behind needs "text"`);
  const font = fonts.display;
  const weight = 700;
  const cap = capHeight(text, font, weight);
  const headTop = c.faceAvg?.top ?? HEIGHT * 0.36;
  const overlap = Math.min(0.6, Math.max(0, num(c, 'overlap', 0.3))); // share of the letter height behind the head
  const kickerSize = kicker ? 104 : 0;
  const roof = SAFE.top + (kicker ? kickerSize + 34 : 0);
  // as wide as the box allows, but the letters must fit between the top of the safe zone and the head
  const byWidth = (num(c, 'width', SAFE_BOX.width) / width100(text, font, weight)) * 100;
  const byHeight = (headTop - roof) / (cap * (1 - overlap));
  const size = Math.max(120, Math.min(byWidth, byHeight));
  const letterH = size * cap;
  const base = headTop + letterH * overlap; // baseline
  const center = SAFE.left + SAFE_BOX.width / 2;
  const out = ease(c.t, c.d - 0.22, 0.22, Easing.in(Easing.cubic));
  const drift = 1 + 0.03 * (c.t / c.d);
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        transformOrigin: `${center}px ${base}px`,
        transform: `scale(${drift + out * 0.25})`,
        filter: out > 0 ? `blur(${out * 14}px)` : undefined,
        opacity: 1 - out,
      }}
    >
      {kicker ? (
        <div
          style={{
            position: 'absolute',
            left: center - WIDTH / 2,
            width: WIDTH,
            top: base - letterH - kickerSize - 34,
            textAlign: 'center',
            fontFamily: fonts.hand,
            fontWeight: 700,
            fontSize: kickerSize,
            lineHeight: 1,
            color: color('light'),
            textShadow: '0 4px 24px rgba(0,0,0,.5)',
            opacity: ease(c.t, 0, 0.12),
            transform: `translateY(${(1 - ease(c.t, 0, 0.35)) * 40}px)`,
          }}
        >
          {kicker}
        </div>
      ) : null}
      <div
        style={{
          position: 'absolute',
          left: center - WIDTH / 2,
          width: WIDTH,
          top: base - size,
          height: size,
          textAlign: 'center',
          whiteSpace: 'pre',
          fontFamily: font,
          fontWeight: weight,
          fontSize: size,
          lineHeight: `${size}px`,
          color: color(str(c, 'color') || undefined, 'accent'),
          textShadow: '0 14px 50px rgba(0,0,0,.45)',
        }}
      >
        {[...text].map((ch, i) => {
          // letters rise from behind the shoulders one by one
          const k = ease(c.t, i * 0.04, 0.42, Easing.out(Easing.back(1.3)));
          return (
            <span
              key={i}
              style={{
                display: 'inline-block',
                opacity: ease(c.t, i * 0.04, 0.1),
                transform: `translateY(${(1 - k) * letterH * 1.1}px)`,
              }}
            >
              {ch}
            </span>
          );
        })}
      </div>
    </div>
  );
};

export const TextBehind: EffectDef = {Behind: Word};
