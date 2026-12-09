import {useEffect, useState} from 'react';
import type {ConfigResponse, EventKind, ThesisCard} from '../api/askTypes';
import {downloadUrl} from '../api/paperApi';
import {fetchConfig, sendEvent} from '../api/studentApi';
import {ChatPane} from '../components/ChatPane';
import {KeyDialog} from '../components/KeyDialog';
import {PaperChatDialog} from '../components/PaperChatDialog';
import {PaperViewer} from '../components/PaperViewer';
import {ResultsPane} from '../components/ResultsPane';
import {Button} from '../components/ui/Button';
import {useApiKey} from '../hooks/useApiKey';
import {useConversation} from '../hooks/useConversation';
import {pickResults} from '../hooks/resultsView';
import {useResultsBackground} from '../hooks/useResultsBackground';

const NO_CONFIG: ConfigResponse = {examples: [], stored_key_available: false};

export function StudentPage() {
  // 設定が届くまでは、キーの窓を出さない（この PC に保存したキーを使えるかが、まだ分からないため）
  const [config, setConfig] = useState<ConfigResponse | null>(null);
  const key = useApiKey(config?.stored_key_available ?? false);
  const chat = useConversation(key.choice);
  const [reading, setReading] = useState<ThesisCard | null>(null);
  const [talking, setTalking] = useState<ThesisCard | null>(null);
  const look = useResultsBackground();

  useEffect(() => {
    fetchConfig().then(setConfig, () => setConfig(NO_CONFIG));
  }, []);

  const record = (turnId: string, kind: EventKind, card?: ThesisCard, position?: number) => {
    void sendEvent({
      turn_id: turnId,
      conversation_id: chat.conversationId,
      kind,
      thesis_id: card?.thesis.id,
      card_position: position,
    });
    if (card === undefined) return;
    if (kind === 'read') setReading(card);
    if (kind === 'chat') setTalking(card);
    if (kind === 'download') window.location.assign(downloadUrl(card.thesis.id));
  };

  return (
    <div className="page">
      <header className="page__header">
        <h1 className="page__title">ラボ論文検索</h1>
        <div className="page__tools">
          <Button variant="text" onClick={look.toggle}>
            {look.background === 'grey' ? '背景を薄い青にする' : '背景を薄い灰色にする'}
          </Button>
          <Button variant="text" onClick={chat.reset} disabled={chat.busy}>
            新しい相談
          </Button>
          <Button variant="text" onClick={key.edit}>
            キーを変更
          </Button>
        </div>
      </header>
      <main className="page__body">
        <ChatPane
          items={chat.items}
          busy={chat.busy || config === null || !key.decided}
          examples={config?.examples ?? []}
          onSend={chat.sendMessage}
          onRate={record}
        />
        <ResultsPane view={pickResults(chat.items)} canChat={key.hasAi} onEvent={record} />
      </main>
      {reading !== null && (
        <PaperViewer thesisId={reading.thesis.id} title={reading.thesis.title} onClose={() => setReading(null)} />
      )}
      {talking !== null && (
        <PaperChatDialog
          thesisId={talking.thesis.id}
          title={talking.thesis.title}
          conversationId={chat.conversationId}
          keyChoice={key.choice}
          onClose={() => setTalking(null)}
        />
      )}
      {config !== null && key.dialogOpen && (
        <KeyDialog canCancel={key.decided} onSave={key.save} onKeyless={key.useWithoutKey} onCancel={key.cancel} />
      )}
    </div>
  );
}
