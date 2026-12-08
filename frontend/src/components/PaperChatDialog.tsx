import {X} from 'lucide-react';
import {useEffect, useRef} from 'react';
import {markImageUrl} from '../api/paperChatApi';
import type {KeyChoice} from '../api/postSse';
import {splitAnswer} from '../hooks/answerParts';
import {usePaperChat, type PaperChatLine} from '../hooks/usePaperChat';
import {Composer} from './Composer';
import {Button} from './ui/Button';
import {Dialog} from './ui/Dialog';

type PaperChatDialogProps = {
  thesisId: string;
  title: string;
  conversationId: string;
  keyChoice: KeyChoice;
  onClose: () => void;
};

/** 1 つの論文について、AI と話す窓。AI は論文の本文を読んで答え、必要なら図・表の画像を出す。 */
export function PaperChatDialog({thesisId, title, conversationId, keyChoice, onClose}: PaperChatDialogProps) {
  const chat = usePaperChat(thesisId, conversationId, keyChoice);
  const bottom = useRef<HTMLDivElement>(null);
  useEffect(() => {
    bottom.current?.scrollIntoView({block: 'nearest'});
  }, [chat.lines]);

  return (
    <Dialog title={`この論文について質問する：${title}`} className="dialog--wide paper-chat" onClose={onClose}>
      <Button className="viewer__close" onClick={onClose}>
        <X size={16} aria-hidden /> 閉じる
      </Button>
      <div className="paper-chat__log" aria-live="polite">
        {chat.lines.length === 0 && (
          <p className="paper-chat__hint">
            AI が論文の本文を読んで答えます。手法、結果、図や表の意味などを聞いてみてください。
          </p>
        )}
        {chat.lines.map(line => (
          <ChatLineView key={line.id} line={line} thesisId={thesisId} />
        ))}
        <div ref={bottom} />
      </div>
      <Composer disabled={chat.busy} placeholder="この論文について質問する…" onSend={chat.send} />
    </Dialog>
  );
}

function ChatLineView({line, thesisId}: {line: PaperChatLine; thesisId: string}) {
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
