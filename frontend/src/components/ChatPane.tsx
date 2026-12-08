import {useEffect, useRef} from 'react';
import type {EventKind} from '../api/askTypes';
import type {ChatItem} from '../hooks/conversationTypes';
import {AssistantMessage} from './AssistantMessage';
import {Composer} from './Composer';
import {Button} from './ui/Button';

type ChatPaneProps = {
  items: ChatItem[];
  busy: boolean;
  examples: string[];
  onSend: (text: string) => void;
  onRate: (turnId: string, kind: Extract<EventKind, 'good' | 'bad'>) => void;
};

const GREETING = 'どのようなことを検索したいですか？';

/** 画面の左側。AI とのやり取りと、いちばん下の入力欄。 */
export function ChatPane({items, busy, examples, onSend, onRate}: ChatPaneProps) {
  const bottom = useRef<HTMLDivElement>(null);
  useEffect(() => {
    bottom.current?.scrollIntoView({block: 'nearest'});
  }, [items]);

  const started = items.length > 0;

  return (
    <section className="chat" aria-label="会話">
      <div className="chat__log" aria-live="polite">
        {!started && (
          <div className="message message--assistant">
            <p className="message__text">{GREETING}</p>
          </div>
        )}
        {items.map(item =>
          item.role === 'assistant' ? (
            <AssistantMessage key={item.id} item={item} onRate={kind => onRate(item.turnId, kind)} />
          ) : (
            <p key={item.id} className="message message--user">
              {item.text}
            </p>
          ),
        )}
        {!started && examples.length > 0 && (
          <div className="examples" role="group" aria-label="例の質問">
            {examples.map(example => (
              <Button key={example} variant="text" onClick={() => onSend(example)}>
                {example}
              </Button>
            ))}
          </div>
        )}
        <div ref={bottom} />
      </div>
      <div className="chat__composer">
        <Composer
          disabled={busy}
          placeholder={started ? '続けて質問する…' : '例：口コミサイトをスクレイピングして感情分析したい'}
          onSend={onSend}
        />
      </div>
    </section>
  );
}
