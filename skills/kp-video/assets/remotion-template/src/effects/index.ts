// Library of ready-made effects: storyboard scene "effects": [{"name": "punch-in", "at_word": 4}].
// Parameters and when to use which: kp-video references/effects.md.
// To add one: a file here, a line in EFFECTS, a section in effects.md; with Behind - also BEHIND in scripts/mask.py
// and the check in scripts/sync-video.mjs.
import type {EffectDef} from './core';
import {Graph} from './Graph';
import {PunchIn} from './PunchIn';
import {TextBehind} from './TextBehind';

export const EFFECTS: Record<string, EffectDef> = {
  'punch-in': PunchIn,
  'text-behind': TextBehind,
  graph: Graph,
};
