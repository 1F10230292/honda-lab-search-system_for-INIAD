import type {Mark} from '../api/paperChatTypes';

export type AnswerPart = {kind: 'text'; text: string} | {kind: 'image'; label: string; mark: Mark};

const MARK = /\[\[[^\]]*\]\]/g;

/**
 * 回答の文を、文章と画像（[[図1]] などの印）に分ける。
 * サーバーが画像に結び付けなかった印（一覧に無い図など）は、消す。
 */
export function splitAnswer(text: string, marks: Record<string, Mark>): AnswerPart[] {
  const parts: AnswerPart[] = [];
  const pushText = (piece: string) => {
    if (piece.trim() !== '') parts.push({kind: 'text', text: piece.trim()});
  };
  let from = 0;
  for (const found of text.matchAll(MARK)) {
    pushText(text.slice(from, found.index));
    const mark = marks[found[0]];
    if (mark !== undefined) {
      parts.push({kind: 'image', label: found[0].replace(/[[\]\s]/g, ''), mark});
    }
    from = found.index + found[0].length;
  }
  pushText(text.slice(from));
  return parts;
}
