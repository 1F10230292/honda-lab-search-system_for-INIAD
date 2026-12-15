import type { EventKind } from "../api/askTypes";
import type { AssistantItem } from "../hooks/conversationTypes";
import { AnswerFooter } from "./AnswerFooter";
import { ProgressSteps } from "./ProgressSteps";

type AssistantMessageProps = {
  item: AssistantItem;
  onRate: (kind: Extract<EventKind, "good" | "bad">) => void;
  /** 押すと、このときの論文を一覧に出す。論文を出していない発言には渡さない。 */
  onPick?: () => void;
  /** いま、このときの論文が一覧に出ている。 */
  shown?: boolean;
};

/** 会話の側に出す、AI の発言 1 つ。論文の一覧は、ここではなく ResultsPane が出す。 */
export function AssistantMessage({
  item,
  onRate,
  onPick,
  shown = false,
}: AssistantMessageProps) {
  // 文章だけの回答（該当なし・説明など）には、ここで評価を付ける。論文を出した回答の評価は、一覧の下に付く
  const textOnly = item.cards.length === 0 && item.texts.length > 0;
  if (onPick !== undefined) {
    return (
      <button
        type="button"
        className="message message--assistant message--pick"
        aria-pressed={shown}
        title="このときの論文を表示する"
        onClick={onPick}
      >
        {item.texts.map((text, index) => (
          <span key={index} className="message__text">
            {text}
          </span>
        ))}
      </button>
    );
  }
  return (
    <div className="message message--assistant">
      {item.texts.map((text, index) => (
        <p key={index} className="message__text">
          {text}
        </p>
      ))}
      <ProgressSteps steps={item.steps} />
      {item.error !== "" && (
        <p className="message__error" role="alert">
          {item.error}
        </p>
      )}
      {item.done && textOnly && (
        <AnswerFooter detail={item.detail} onRate={onRate} />
      )}
    </div>
  );
}
