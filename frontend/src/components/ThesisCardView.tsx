import type {EventKind, ThesisCard} from '../api/askTypes';
import {Button} from './ui/Button';

type ThesisCardViewProps = {
  card: ThesisCard;
  /** 読む・AI と話す・ダウンロードを押したとき（記録と、窓を開く処理は、呼ぶ側が行う）。 */
  onPaperAction: (kind: Extract<EventKind, 'read' | 'chat' | 'download'>) => void;
  /** AI と話せるのは、キーがあるときだけ。 */
  canChat: boolean;
};

/** 一覧の中の、卒論 1 件。 */
export function ThesisCardView({card, onPaperAction, canChat}: ThesisCardViewProps) {
  const {thesis} = card;
  return (
    <li className="result">
      <h3 className="result__headline">{card.headline}</h3>
      <p className="result__meta">論文：{thesis.title}</p>
      {card.tags.length > 0 && (
        <div className="result__tags">
          <span className="result__tags-label">近い点</span>
          <ul aria-label="近い点">
            {card.tags.map(tag => (
              <li key={tag}>{tag}</li>
            ))}
          </ul>
        </div>
      )}
      {thesis.summary !== null && thesis.summary !== card.headline && (
        <p className="result__summary">{thesis.summary}</p>
      )}
      {thesis.project !== null && <p className="result__meta">関連プロジェクト：{thesis.project}</p>}
      {thesis.url_note !== '' && <p className="result__meta">{thesis.url_note}</p>}
      <div className="result__actions">
        {card.has_paper && canChat && (
          <Button variant="text" onClick={() => onPaperAction('chat')}>
            この論文について質問する
          </Button>
        )}
        {card.has_paper && (
          <Button variant="text" onClick={() => onPaperAction('read')}>
            論文を読む
          </Button>
        )}
        {card.has_paper && (
          <Button variant="text" onClick={() => onPaperAction('download')}>
            ダウンロード
          </Button>
        )}
        {thesis.folder_url !== null && <TextLink href={thesis.folder_url} label="フォルダ" />}
        {thesis.paper_url !== null && <TextLink href={thesis.paper_url} label="論文（リンク）" />}
      </div>
    </li>
  );
}

function TextLink({href, label}: {href: string; label: string}) {
  return (
    <a className="button button--text" href={href} target="_blank" rel="noopener noreferrer">
      {label}
    </a>
  );
}
