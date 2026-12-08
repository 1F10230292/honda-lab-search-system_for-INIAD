import {useState} from 'react';
import {paperChat} from '../api/paperChatApi';
import type {KeyChoice} from '../api/postSse';
import type {ChatLine, Highlight, Mark, PaperChatEvent} from '../api/paperChatTypes';
import {newId} from './conversationTypes';

export type PaperChatLine =
  | {id: string; role: 'user'; text: string}
  | {
      id: string;
      role: 'assistant';
      text: string;
      marks: Record<string, Mark>;
      highlights: Highlight[];
      status: string;
      error: string;
    };

type AssistantLine = Extract<PaperChatLine, {role: 'assistant'}>;

const MAX_HISTORY = 20;
const MAX_TEXT = 4000;

function applyEvent(line: AssistantLine, event: PaperChatEvent): AssistantLine {
  switch (event.type) {
    case 'status':
      return {...line, status: event.text};
    case 'answer':
      return {...line, status: '', text: event.text, marks: event.marks, highlights: event.highlights};
    case 'error':
      return {...line, status: '', error: event.message};
    case 'done':
      return {...line, status: ''};
  }
}

function toHistory(lines: PaperChatLine[]): ChatLine[] {
  return lines
    .filter(line => line.text !== '')
    .map(line => ({role: line.role, text: line.text.slice(0, MAX_TEXT)}))
    .slice(-MAX_HISTORY);
}

/** 1 つの論文について AI と話すための状態。窓を閉じると、やり取りは消える。 */
export function usePaperChat(thesisId: string, conversationId: string, key: KeyChoice) {
  const [lines, setLines] = useState<PaperChatLine[]>([]);
  const [busy, setBusy] = useState(false);

  const send = async (question: string) => {
    setBusy(true);
    let answer: AssistantLine = {
      id: newId(),
      role: 'assistant',
      text: '',
      marks: {},
      highlights: [],
      status: '',
      error: '',
    };
    const history = toHistory(lines);
    setLines(current => [...current, {id: newId(), role: 'user', text: question}, answer]);
    const request = {conversation_id: conversationId, thesis_id: thesisId, question, history};
    await paperChat(request, key, event => {
      answer = applyEvent(answer, event);
      const snapshot = answer;
      setLines(current => current.map(line => (line.id === snapshot.id ? snapshot : line)));
    });
    setBusy(false);
  };

  return {lines, busy, send: (question: string) => void send(question)};
}
