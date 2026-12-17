import {Fragment, useEffect, useRef} from 'react';
import type {EventKind} from '../api/askTypes';
import type {ChatItem} from '../hooks/conversationTypes';
import {resultTargets} from '../hooks/resultsView';
import {useTipOnce} from '../hooks/useTipOnce';
import {AssistantMessage} from './AssistantMessage';
import {Composer} from './Composer';
import {UserMessage} from './UserMessage';
import {Button} from './ui/Button';
import {Tip} from './ui/Tip';

type ChatPaneProps = {
  items: ChatItem[];
  busy: boolean;
  examples: string[];
  onSend: (text: string) => void;
  onRate: (turnId: string, kind: Extract<EventKind, 'good' | 'bad'>) => void;
  /** いま一覧に出している回答の id（無ければ空）。 */
  shownId: string;
  /** 発言を押して、そのときの論文を一覧に出す。 */
  onPick: (answerId: string) => void;
};

const GREETING = '本多ラボの卒業生の論文を検索できます。\nどのようなことを検索したいですか？';

/** 画面の右側。AI とのやり取りと、いちばん下の入力欄。 */
export function ChatPane({items, busy, examples, onSend, onRate, shownId, onPick}: ChatPaneProps) {
  const bottom = useRef<HTMLDivElement>(null);
  useEffect(() => {
    bottom.current?.scrollIntoView({block: 'nearest'});
  }, [items]);

  const started = items.length > 0;
  const targets = resultTargets(items);
  // 見直せる結果が 2 つ以上になったら、前の結果に戻れることを知らせる
  const tip = useTipOnce('thesis-chat-pick-tip');
  // 吹き出しは、1 つ前の「押せる質問」に付ける（いちばん新しい質問は、押しても変わらないため）
  const tipItemId = items.filter(item => item.role === 'user' && targets[item.id] !== undefined).at(-2)?.id;
  const pick = (itemId: string) => {
    const answerId = targets[itemId];
    return answerId === undefined ? undefined : () => onPick(answerId);
  };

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
            <AssistantMessage
              key={item.id}
              item={item}
              onRate={kind => onRate(item.turnId, kind)}
              onPick={pick(item.id)}
              shown={item.id === shownId}
            />
          ) : (
            <Fragment key={item.id}>
              <UserMessage text={item.text} onPick={pick(item.id)} shown={targets[item.id] === shownId} />
              {tip.open && item.id === tipItemId && (
                <Tip className="chat__tip" onClose={tip.close}>
                  クリックすると検索結果を見直せます
                </Tip>
              )}
            </Fragment>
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
          placeholder={started ? '続けて質問する…' : '例：画像認識を使った研究を知りたい'}
          onSend={onSend}
        />
      </div>
    </section>
  );
}
