import {X} from 'lucide-react';
import type {ReactNode} from 'react';

type TipProps = {
  id?: string;
  /** 置き場所と、三角の向きを決めるクラス。見た目（紺の地に白い文字）は、ここで 1 つに決める。 */
  className: string;
  children: ReactNode;
  onClose: () => void;
};

/** 使い方を知らせる吹き出し。×で閉じられる。 */
export function Tip({id, className, children, onClose}: TipProps) {
  return (
    <p id={id} className={`tip ${className}`} role="note">
      {children}
      <button type="button" className="tip__close" aria-label="案内を閉じる" onClick={onClose}>
        <X size={14} aria-hidden />
      </button>
    </p>
  );
}
