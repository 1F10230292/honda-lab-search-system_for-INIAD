import {X} from 'lucide-react';
import {useEffect, useRef, useState} from 'react';
import type {KeyChoice} from '../api/postSse';
import {currentFocus, type Picked} from '../hooks/paperFocus';
import {usePaperChat} from '../hooks/usePaperChat';
import {Composer} from './Composer';
import {PaperChatLineView} from './PaperChatLineView';
import {PaperPages} from './PaperPages';
import {Button} from './ui/Button';
import {Dialog} from './ui/Dialog';

type PaperChatDialogProps = {
  thesisId: string;
  title: string;
  conversationId: string;
  keyChoice: KeyChoice;
  onClose: () => void;
};

/**
 * 1 つの論文について、AI と話す窓。左に論文、右に会話。
 * AI が根拠にした文・図・表は、左の論文の上にマーカーで示す。
 */
export function PaperChatDialog({thesisId, title, conversationId, keyChoice, onClose}: PaperChatDialogProps) {
  const chat = usePaperChat(thesisId, conversationId, keyChoice);
  const [picked, setPicked] = useState<Picked | null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  useEffect(() => {
    bottom.current?.scrollIntoView({block: 'nearest'});
  }, [chat.lines]);

  const send = (question: string) => {
    // 新しい回答が来たら、その回答の場所を見せる
    setPicked(null);
    chat.send(question);
  };

  return (
    <Dialog title={`この論文について質問する：${title}`} className="paper-talk" onClose={onClose}>
      <Button className="paper-talk__close" onClick={onClose}>
        <X size={16} aria-hidden /> 閉じる
      </Button>
      <div className="paper-talk__body">
        <section className="paper-talk__paper" aria-label="論文">
          <PaperPages thesisId={thesisId} focus={currentFocus(chat.lines, picked)} />
        </section>
        <section className="paper-talk__chat" aria-label="会話">
          <div className="paper-chat__log" aria-live="polite">
            {chat.lines.length === 0 && (
              <p className="paper-chat__hint">
                AI が論文の本文を読んで答えます。手法、結果、図や表の意味などを聞いてみてください。
                答えの根拠になった場所は、左の論文に印が付きます。
              </p>
            )}
            {chat.lines.map(line => (
              <PaperChatLineView
                key={line.id}
                line={line}
                thesisId={thesisId}
                onShow={index => setPicked(old => ({lineId: line.id, index, tick: (old?.tick ?? 0) + 1}))}
              />
            ))}
            <div ref={bottom} />
          </div>
          <Composer disabled={chat.busy} placeholder="この論文について質問する…" onSend={send} />
        </section>
      </div>
    </Dialog>
  );
}
