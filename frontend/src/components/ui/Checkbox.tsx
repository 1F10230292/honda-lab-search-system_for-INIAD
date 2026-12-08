import type {InputHTMLAttributes} from 'react';

type CheckboxProps = Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> & {
  label: string;
  /** 見た目ではラベルを出さず、読み上げにだけ伝えるとき（一覧の行を選ぶ四角など）。 */
  hideLabel?: boolean;
};

export function Checkbox({label, hideLabel = false, ...rest}: CheckboxProps) {
  return (
    <label className="check">
      <input type="checkbox" className="check__box" {...rest} />
      <span className={hideLabel ? 'visually-hidden' : ''}>{label}</span>
    </label>
  );
}
