import {useEffect, useRef, type ReactNode} from 'react';

type DialogProps = {
  title: string;
  /** Esc や外側を押したとき。渡さなければ、閉じられない窓になる。 */
  onClose?: () => void;
  children: ReactNode;
};

/** 開いている間は、フォーカスが窓の外へ出ない（ブラウザの dialog の働きを使う）。 */
export function Dialog({title, onClose, children}: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    if (dialog !== null && !dialog.open) dialog.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      className="dialog"
      aria-label={title}
      onCancel={event => {
        event.preventDefault();
        onClose?.();
      }}
    >
      <h2 className="dialog__title">{title}</h2>
      {children}
    </dialog>
  );
}
