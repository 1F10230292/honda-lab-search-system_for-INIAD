import {BookOpen, Download, ExternalLink, MessageSquare} from 'lucide-react';
import type {EventKind, ThesisCard} from '../api/askTypes';
import {Button} from './ui/Button';
import {Card} from './ui/Card';

type ThesisCardViewProps = {
  card: ThesisCard;
  /** 読む・AI と話す・ダウンロードを押したとき（記録と、窓を開く処理は、呼ぶ側が行う）。 */
  onPaperAction: (kind: Extract<EventKind, 'read' | 'chat' | 'download'>) => void;
  /** AI と話せるのは、キーがあるときだけ。 */
  canChat: boolean;
};

export function ThesisCardView({card, onPaperAction, canChat}: ThesisCardViewProps) {
  const {thesis} = card;
  return (
    <Card className="thesis-card">
      <h3 className="thesis-card__headline">{card.headline}</h3>
      <p className="thesis-card__title">
        <span className="thesis-card__id">{thesis.id}</span>
        {thesis.title}
      </p>
      {thesis.summary !== null && thesis.summary !== card.headline && (
        <p className="thesis-card__summary">{thesis.summary}</p>
      )}
      {card.tags.length > 0 && (
        <ul className="thesis-card__tags" aria-label="近い点">
          {card.tags.map(tag => (
            <li key={tag}>{tag}</li>
          ))}
        </ul>
      )}
      {thesis.project !== null && <p className="thesis-card__project">関連プロジェクト：{thesis.project}</p>}
      {thesis.url_note !== '' && <p className="thesis-card__note">{thesis.url_note}</p>}
      <div className="thesis-card__actions">
        {thesis.folder_url !== null && <LinkButton href={thesis.folder_url} label="フォルダ" />}
        {thesis.paper_url !== null && <LinkButton href={thesis.paper_url} label="論文" />}
        {card.has_paper && (
          <>
            <Button onClick={() => onPaperAction('read')}>
              <BookOpen size={16} aria-hidden /> 論文を読む
            </Button>
            {canChat && (
              <Button onClick={() => onPaperAction('chat')}>
                <MessageSquare size={16} aria-hidden /> AI と話す
              </Button>
            )}
            <Button onClick={() => onPaperAction('download')}>
              <Download size={16} aria-hidden /> ダウンロード
            </Button>
          </>
        )}
      </div>
    </Card>
  );
}

function LinkButton({href, label}: {href: string; label: string}) {
  return (
    <a className="button" href={href} target="_blank" rel="noopener noreferrer">
      <ExternalLink size={16} aria-hidden /> {label}
    </a>
  );
}
