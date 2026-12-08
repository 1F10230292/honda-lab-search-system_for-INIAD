import {useEffect, useRef} from 'react';
import {fillForm, type EntryProcessor} from '../a2ui/entryProcessor';
import type {EventKind} from '../api/askTypes';
import type {ChatItem} from '../hooks/conversationTypes';
import {AssistantMessage} from './AssistantMessage';
import {Composer} from './Composer';
import {Button} from './ui/Button';

type ChatPaneProps = {
  items: ChatItem[];
  processor: EntryProcessor;
  busy: boolean;
  examples: string[];
  onSend: (text: string) => void;
  onRate: (turnId: string, kind: Extract<EventKind, 'good' | 'bad'>) => void;
};

/** 画面の左側。AI とのやり取りと、いちばん下の入力欄。 */
export function ChatPane({items, processor, busy, examples, onSend, onRate}: ChatPaneProps) {
  const bottom = useRef<HTMLDivElement>(null);
  useEffect(() => {
    bottom.current?.scrollIntoView({block: 'nearest'});
  }, [items]);

  // 最初の質問は、入口のフォームから受け付ける。下の入力欄は、そのあとで使えるようにする
  const formUsed = items.some(item => item.role === 'user');
  const formSurface = items.flatMap(item => (item.role === 'assistant' ? item.surfaceIds : []))[0];
  const showExamples = !formUsed && formSurface !== undefined && examples.length > 0;

  return (
    <section className="chat" aria-label="会話">
      <div className="chat__log" aria-live="polite">
        {items.map(item =>
          item.role === 'assistant' ? (
            <AssistantMessage
              key={item.id}
              item={item}
              processor={processor}
              onRate={kind => onRate(item.turnId, kind)}
            />
          ) : item.shown ? (
            <p key={item.id} className="message message--user">
              {item.text}
            </p>
          ) : null,
        )}
        {showExamples && (
          <div className="examples" role="group" aria-label="例の質問">
            {examples.map(example => (
              <Button key={example} variant="text" onClick={() => fillForm(processor, formSurface, example)}>
                {example}
              </Button>
            ))}
          </div>
        )}
        <div ref={bottom} />
      </div>
      <div className="chat__composer">
        <Composer
          disabled={busy || !formUsed}
          placeholder={formUsed ? '続けて質問する…' : '最初の質問は、上の欄に入れてください'}
          onSend={onSend}
        />
      </div>
    </section>
  );
}
