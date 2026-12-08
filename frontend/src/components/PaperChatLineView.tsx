import {markImageUrl} from '../api/paperChatApi';
import {splitAnswer} from '../hooks/answerParts';
import type {PaperChatLine} from '../hooks/usePaperChat';
import {Button} from './ui/Button';

type PaperChatLineViewProps = {
  line: PaperChatLine;
  thesisId: string;
  /** 「論文で見る」の 1 つを押したとき。index は、その回答のマーカーの番号。 */
  onShow: (index: number) => void;
};

export function PaperChatLineView({line, thesisId, onShow}: PaperChatLineViewProps) {
  if (line.role === 'user') return <p className="message message--user">{line.text}</p>;
  return (
    <div className="message message--assistant">
      {splitAnswer(line.text, line.marks).map((part, index) =>
        part.kind === 'text' ? (
          <p key={index} className="message__text">
            {part.text}
          </p>
        ) : (
          <img
            key={index}
            className="paper-chat__figure"
            src={markImageUrl(thesisId, part.mark)}
            alt={`論文の ${part.label}`}
            loading="lazy"
          />
        ),
      )}
      {line.highlights.length > 0 && (
        <div className="paper-chat__places" role="group" aria-label="論文で見る">
          <span className="paper-chat__places-label">論文で見る</span>
          {line.highlights.map((item, index) => (
            <Button key={index} variant="text" onClick={() => onShow(index)}>
              {item.label}
            </Button>
          ))}
        </div>
      )}
      {line.status !== '' && (
        <p className="message__status" role="status">
          {line.status}…
        </p>
      )}
      {line.error !== '' && (
        <p className="message__error" role="alert">
          {line.error}
        </p>
      )}
    </div>
  );
}
