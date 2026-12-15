import {Trash2, X} from 'lucide-react';
import {useState} from 'react';
import {shortTime} from '../hooks/historyItems';
import {useHistory} from '../hooks/useHistory';
import {Button} from './ui/Button';
import {Dialog} from './ui/Dialog';

type HistoryDialogProps = {
  onOpenConversation: (id: string) => void;
  onOpenPaperChat: (thesisId: string, title: string) => void;
  onClose: () => void;
};

type RowProps = {title: string; note: string; onOpen: () => void; onDelete: () => void};

function HistoryRow({title, note, onOpen, onDelete}: RowProps) {
  return (
    <li className="history__row">
      <button type="button" className="history__open" onClick={onOpen}>
        <span className="history__title">{title}</span>
        <span className="history__note">{note}</span>
      </button>
      <Button variant="text" aria-label={`「${title}」を消す`} onClick={onDelete}>
        <Trash2 size={16} aria-hidden />
      </Button>
    </li>
  );
}

/** 自分の過去の会話の一覧（F-S72）。選ぶと、続きから再開できる。 */
export function HistoryDialog({onOpenConversation, onOpenPaperChat, onClose}: HistoryDialogProps) {
  const history = useHistory();
  const [confirming, setConfirming] = useState(false);
  const {conversations, paperChats} = history;
  const empty = conversations !== null && conversations.length === 0 && paperChats.length === 0;
  return (
    <Dialog title="履歴" className="history" onClose={onClose}>
      <p className="dialog__text">最後に話してから 30 日たった会話は、自動で消えます。</p>
      {history.error !== '' && <p className="message__error">{history.error}</p>}
      {conversations === null && history.error === '' && <p className="dialog__text">読み込んでいます…</p>}
      {empty && <p className="dialog__text">まだ、履歴はありません。</p>}
      {conversations !== null && conversations.length > 0 && (
        <section aria-label="検索の会話">
          <h3 className="history__heading">検索の会話</h3>
          <ul className="history__list">
            {conversations.map(item => (
              <HistoryRow
                key={item.id}
                title={item.title}
                note={`${shortTime(item.updated_at)}・質問 ${item.turns} 回`}
                onOpen={() => onOpenConversation(item.id)}
                onDelete={() => history.removeConversation(item.id)}
              />
            ))}
          </ul>
        </section>
      )}
      {paperChats.length > 0 && (
        <section aria-label="論文との会話">
          <h3 className="history__heading">論文との会話（AI と話す）</h3>
          <ul className="history__list">
            {paperChats.map(item => (
              <HistoryRow
                key={item.thesis_id}
                title={item.title}
                note={`${shortTime(item.updated_at)}・質問 ${item.turns} 回`}
                onOpen={() => onOpenPaperChat(item.thesis_id, item.title)}
                onDelete={() => history.removePaperChat(item.thesis_id)}
              />
            ))}
          </ul>
        </section>
      )}
      <div className="dialog__actions">
        <Button onClick={onClose}>
          <X size={16} aria-hidden /> 閉じる
        </Button>
        {!empty && !confirming && <Button onClick={() => setConfirming(true)}>すべて消す</Button>}
        {confirming && (
          <Button
            variant="primary"
            onClick={() => {
              history.removeAll();
              setConfirming(false);
            }}
          >
            本当にすべて消す（元に戻せません）
          </Button>
        )}
      </div>
    </Dialog>
  );
}
