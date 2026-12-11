import {useEffect, useState} from 'react';
import {fetchConversation} from '../api/accountApi';
import type {ConfigResponse, EventKind, ThesisCard} from '../api/askTypes';
import {downloadUrl} from '../api/paperApi';
import {fetchConfig, sendEvent} from '../api/studentApi';
import {toChatItems} from '../hooks/historyItems';
import {pickResults} from '../hooks/resultsView';
import {useApiKey} from '../hooks/useApiKey';
import {useConversation} from '../hooks/useConversation';
import {AccountDialog} from './AccountDialog';
import {ChatPane} from './ChatPane';
import {HistoryDialog} from './HistoryDialog';
import {KeyDialog} from './KeyDialog';
import {PaperChatDialog} from './PaperChatDialog';
import {PaperViewer} from './PaperViewer';
import {ResultsPane} from './ResultsPane';
import {Button} from './ui/Button';

const NO_CONFIG: ConfigResponse = {examples: [], stored_key_available: false};
type Paper = {thesisId: string; title: string};
type Panel = 'none' | 'history' | 'account';
const paperOf = (card: ThesisCard): Paper => ({thesisId: card.thesis.id, title: card.thesis.title});

type StudentHomeProps = {loginId: string; onLogOut: () => void};

/** ログインしたあとの学生画面：左に論文の一覧、右に会話。 */
export function StudentHome({loginId, onLogOut}: StudentHomeProps) {
  // 設定が届くまでは、キーの窓を出さない（この PC に保存したキーを使えるかが、まだ分からないため）
  const [config, setConfig] = useState<ConfigResponse | null>(null);
  const key = useApiKey(config?.stored_key_available ?? false);
  const chat = useConversation(key.choice);
  const [reading, setReading] = useState<Paper | null>(null);
  const [talking, setTalking] = useState<Paper | null>(null);
  const [panel, setPanel] = useState<Panel>('none');

  useEffect(() => {
    fetchConfig().then(setConfig, () => setConfig(NO_CONFIG));
  }, []);

  const record = (turnId: string, kind: EventKind, card?: ThesisCard, position?: number) => {
    const ids = {turn_id: turnId, conversation_id: chat.conversationId};
    void sendEvent({...ids, kind, thesis_id: card?.thesis.id, card_position: position});
    if (card === undefined) return;
    if (kind === 'read') setReading(paperOf(card));
    if (kind === 'chat') setTalking(paperOf(card));
    if (kind === 'download') window.location.assign(downloadUrl(card.thesis.id));
  };
  const resume = (id: string) => {
    setPanel('none');
    void fetchConversation(id).then(detail => chat.load(detail.id, toChatItems(detail.turns)), () => undefined);
  };

  return (
    <div className="page">
      <header className="page__header">
        <h1 className="page__title">ラボ論文検索</h1>
        <div className="page__tools">
          <Button variant="text" onClick={() => setPanel('history')} disabled={chat.busy}>
            履歴
          </Button>
          <Button variant="text" onClick={chat.reset} disabled={chat.busy}>
            新しい相談
          </Button>
          <Button variant="text" onClick={key.edit}>
            キーを変更
          </Button>
          <Button variant="text" onClick={() => setPanel('account')}>
            アカウント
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
      {reading !== null && <PaperViewer thesisId={reading.thesisId} title={reading.title} onClose={() => setReading(null)} />}
      {talking !== null && (
        <PaperChatDialog
          thesisId={talking.thesisId}
          title={talking.title}
          conversationId={chat.conversationId}
          keyChoice={key.choice}
          onClose={() => setTalking(null)}
        />
      )}
      {panel === 'history' && (
        <HistoryDialog
          onOpenConversation={resume}
          onOpenPaperChat={(thesisId, title) => {
            setPanel('none');
            setTalking({thesisId, title});
          }}
          onClose={() => setPanel('none')}
        />
      )}
      {panel === 'account' && <AccountDialog loginId={loginId} onLogOut={onLogOut} onClose={() => setPanel('none')} />}
      {config !== null && key.dialogOpen && (
        <KeyDialog canCancel={key.decided} onSave={key.save} onKeyless={key.useWithoutKey} onCancel={key.cancel} />
      )}
    </div>
  );
}
