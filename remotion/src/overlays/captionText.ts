import type {Word} from "../types";

/** Caption text helpers shared by the caption styles (andy's round-2 caption study, 16 Dec 2026). */

const ONES: Record<string, number> = {
  zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10,
  eleven: 11, twelve: 12, thirteen: 13, fourteen: 14, fifteen: 15, sixteen: 16, seventeen: 17, eighteen: 18,
  nineteen: 19,
};
const TENS: Record<string, number> = {twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60, seventy: 70, eighty: 80, ninety: 90};
const SCALES: Record<string, string> = {thousand: "thousand", million: "million", billion: "billion", trillion: "trillion"};

const bare = (s: string) => s.toLowerCase().replace(/[^a-z-]/g, "");
const tail = (s: string) => s.match(/[.,!?;:]+$/)?.[0] ?? "";

/** Value of one spoken number word ("forty", "thirty-nine"), or null. */
const wordValue = (w: string): number | null => {
  const b = bare(w);
  if (b in ONES) return ONES[b];
  if (b in TENS) return TENS[b];
  const m = b.match(/^([a-z]+)-([a-z]+)$/);
  if (m && m[1] in TENS && m[2] in ONES && ONES[m[2]] < 10) return TENS[m[1]] + ONES[m[2]];
  return null;
};

const isNumberish = (w: string) => wordValue(w) !== null || bare(w) === "point" || bare(w) === "hundred";

/**
 * Turn spoken numbers back into figures for the screen: "ten point four billion dollars" -> "$10.4 billion",
 * "forty percent" -> "40%", "four thirty-nine" (a price) -> "$4.39". Narration is written out for the voice;
 * viewers read digits faster (round-1 bug: captions showed spelled-out numbers).
 */
export const normaliseNumbers = (words: Word[]): Word[] => {
  const out: Word[] = [];
  let i = 0;
  while (i < words.length) {
    if (wordValue(words[i].text) === null) {
      out.push(words[i]);
      i++;
      continue;
    }
    // collect a run of number words
    let j = i;
    const run: string[] = [];
    while (j < words.length && isNumberish(words[j].text) && (j === i || !/[.,!?;:]$/.test(words[j - 1].text))) {
      run.push(bare(words[j].text));
      j++;
    }
    while (run.length && (run[run.length - 1] === "point")) { run.pop(); j--; }
    let text: string;
    const vals = run.map((r) => wordValue(r));
    if (run.length === 2 && vals[0] !== null && vals[1] !== null && vals[0]! < 10 && vals[1]! >= 10) {
      text = `${vals[0]}.${vals[1]}`;                    // "four thirty-nine" -> 4.39 (a price)
    } else {
      let whole = 0, cur = 0, frac = "", afterPoint = false;
      for (const r of run) {
        const v = wordValue(r);
        if (afterPoint && v !== null) frac += String(v);
        else if (r === "point") afterPoint = true;
        else if (r === "hundred") cur *= 100;
        else if (v !== null) cur += v;
      }
      whole += cur;
      text = frac ? `${whole}.${frac}` : String(whole);
    }
    let end = words[j - 1].end;
    let last = words[j - 1].text;
    // scale word, then unit
    const next = words[j]?.text ?? "";
    if (bare(next) in SCALES) { text += " " + SCALES[bare(next)]; end = words[j].end; last = next; j++; }
    const unit = bare(words[j]?.text ?? "");
    if (unit === "dollars" || unit === "dollar") { text = "$" + text; end = words[j].end; last = words[j].text; j++; }
    else if (unit === "percent") { text += "%"; end = words[j].end; last = words[j].text; j++; }
    else if (/^\d+\.\d\d$/.test(text)) text = "$" + text;
    out.push({text: text + tail(last), start: words[i].start, end});
    i = j;
  }
  return out;
};

/** Numbers, money and percentages are the words worth colouring. */
export const isKeyword = (w: string) => /[$%€£]|\d/.test(w);

export type Page = {words: Word[]; start: number; end: number};

/** Group words into caption pages: break on pauses, sentence ends, or word / character limits. */
export const paginate = (words: Word[], maxWords: number, maxChars: number, hold = 0.5): Page[] => {
  const pages: Page[] = [];
  let cur: Word[] = [];
  const flush = () => {
    if (cur.length) pages.push({words: cur, start: cur[0].start, end: cur[cur.length - 1].end});
    cur = [];
  };
  words.forEach((w, i) => {
    const len = cur.reduce((n, x) => n + x.text.length + 1, 0) + w.text.length;
    // never leave one orphan word ("it.") on its own page: a sentence's last word may overflow by one
    const orphan = /[.!?]$/.test(w.text) && cur.length <= maxWords && len <= maxChars + 8;
    if (cur.length && (cur.length >= maxWords || len > maxChars) && !orphan) flush();
    cur.push(w);
    const next = words[i + 1];
    if (!next || next.start - w.end > 0.35 || /[.!?]$/.test(w.text)) flush();
  });
  // hold each page until the next starts (no flicker in short gaps), at most `hold` s after its last word
  pages.forEach((p, i) => {
    const next = pages[i + 1];
    p.end = next ? Math.min(next.start, p.end + hold) : p.end + hold;
  });
  return pages;
};
