import {PanelLeftClose, PanelLeftOpen, X} from 'lucide-react';
import {type CSSProperties, useEffect, useRef, useState} from 'react';
import type {KeyChoice} from '../api/postSse';
import {currentFocus, type Picked} from '../hooks/paperFocus';
import {useFigureSize} from '../hooks/useFigureSize';
import {usePaperChat} from '../hooks/usePaperChat';
import {Composer} from './Composer';
import {FigureSizePicker} from './FigureSizePicker';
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
 * 論文は隠せる（隠すと、会話が窓いっぱいに広がる）。
 */
export function PaperChatDialog({thesisId, title, conversationId, keyChoice, onClose}: PaperChatDialogProps) {
  const chat = usePaperChat(thesisId, conversationId, keyChoice);
  const [picked, setPicked] = useState<Picked | null>(null);
  const [paperShown, setPaperShown] = useState(true);
  const [figureSize, setFigureSize] = useFigureSize();
  const bodyStyle = {'--chat-figure-max': `${figureSize}px`} as CSSProperties;
  // 吹き出しは、この窓を開くたびに出す（ボタンを使うか、× で閉じるまで）
  const [tipShown, setTipShown] = useState(true);
  const togglePaper = () => {
    setTipShown(false);
    setPaperShown(shown => !shown);
  };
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
      <div className="paper-talk__tools">
        {tipShown && (
          <p id="paper-hide-tip" className="paper-talk__tip" role="note">
            論文を隠すと、チャットを大きくできます
            <button type="button" className="paper-talk__tip-close" aria-label="案内を閉じる" onClick={() => setTipShown(false)}>
              <X size={14} aria-hidden />
            </button>
          </p>
        )}
        <Button onClick={togglePaper} aria-describedby={tipShown ? 'paper-hide-tip' : undefined}>
          {paperShown ? <PanelLeftClose size={16} aria-hidden /> : <PanelLeftOpen size={16} aria-hidden />}
          {paperShown ? '論文を隠す' : '論文を表示する'}
        </Button>
        <Button onClick={onClose}>
          <X size={16} aria-hidden /> 閉じる
        </Button>
      </div>
      <div
        className={paperShown ? 'paper-talk__body' : 'paper-talk__body paper-talk__body--chat-only'}
        style={bodyStyle}
      >
        {/* 隠している間も、読み込んだページと見ていた場所は残す */}
        <section className="paper-talk__paper" aria-label="論文" hidden={!paperShown}>
          <PaperPages thesisId={thesisId} focus={currentFocus(chat.lines, picked)} />
        </section>
        <section className="paper-talk__chat" aria-label="会話">
          {!paperShown && <FigureSizePicker size={figureSize} onChoose={setFigureSize} />}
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
                onShow={index => {
                  // 論文を隠していても、「論文で見る」を押したら出す
                  setPaperShown(true);
                  setPicked(old => ({lineId: line.id, index, tick: (old?.tick ?? 0) + 1}));
                }}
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
