import {KeyRound, RotateCcw} from 'lucide-react';
import {useEffect, useRef, useState} from 'react';
import {fillForm} from '../a2ui/entryProcessor';
import type {EventKind, ThesisCard} from '../api/askTypes';
import {downloadUrl} from '../api/paperApi';
import {fetchConfig, sendEvent} from '../api/studentApi';
import {AssistantMessage} from '../components/AssistantMessage';
import {Composer} from '../components/Composer';
import {KeyDialog} from '../components/KeyDialog';
import {PaperViewer} from '../components/PaperViewer';
import {Button} from '../components/ui/Button';
import {useApiKey} from '../hooks/useApiKey';
import {useConversation} from '../hooks/useConversation';

export function StudentPage() {
  const key = useApiKey();
  const chat = useConversation(key.apiKey, key.decided);
  const [examples, setExamples] = useState<string[]>([]);
  const bottom = useRef<HTMLDivElement>(null);
  const [reading, setReading] = useState<ThesisCard | null>(null);

  useEffect(() => {
    fetchConfig().then(config => setExamples(config.examples), () => setExamples([]));
  }, []);
  useEffect(() => {
    bottom.current?.scrollIntoView({block: 'end'});
  }, [chat.items]);

  // 最初の質問は、入口のフォームから受け付ける。下の入力欄は、そのあとで使えるようにする
  const formUsed = chat.items.some(item => item.role === 'user');
  const formSurface = chat.items.flatMap(item => (item.role === 'assistant' ? item.surfaceIds : []))[0];

  const record = (turnId: string) => (kind: EventKind, card?: ThesisCard, position?: number) => {
    void sendEvent({
      turn_id: turnId,
      conversation_id: chat.conversationId,
      kind,
      thesis_id: card?.thesis.id,
      card_position: position,
    });
    if (card === undefined) return;
    if (kind === 'read') setReading(card);
    if (kind === 'download') window.location.assign(downloadUrl(card.thesis.id));
  };

  return (
    <div className="page">
      <header className="page__header">
        <h1 className="page__title">卒論検索</h1>
        <div className="page__tools">
          <Button onClick={key.edit}>
            <KeyRound size={16} aria-hidden /> キーを変更
          </Button>
          <Button onClick={chat.reset} disabled={chat.busy}>
            <RotateCcw size={16} aria-hidden /> 会話をリセット
          </Button>
        </div>
      </header>
      <main className="page__main" aria-live="polite">
        {chat.items.map(item =>
          item.role === 'user' ? (
            <p key={item.id} className="message message--user">
              {item.text}
            </p>
          ) : (
            <AssistantMessage
              key={item.id}
              item={item}
              processor={chat.processor}
              onEvent={record(item.turnId)}
              canChat={false}
            />
          ),
        )}
        {!formUsed && formSurface !== undefined && examples.length > 0 && (
          <div className="examples" role="group" aria-label="例の質問">
            {examples.map(example => (
              <Button key={example} onClick={() => fillForm(chat.processor, formSurface, example)}>
                {example}
              </Button>
            ))}
          </div>
        )}
        <div ref={bottom} />
      </main>
      <footer className="page__footer">
        <Composer
          disabled={chat.busy || !formUsed}
          placeholder={formUsed ? '続けて質問できます' : '最初の質問は、上の欄に入れてください'}
          onSend={chat.sendMessage}
        />
      </footer>
      {reading !== null && (
        <PaperViewer thesisId={reading.thesis.id} title={reading.thesis.title} onClose={() => setReading(null)} />
      )}
      {key.dialogOpen && (
        <KeyDialog canCancel={key.decided} onSave={key.save} onKeyless={key.useWithoutKey} onCancel={key.cancel} />
      )}
    </div>
  );
}
